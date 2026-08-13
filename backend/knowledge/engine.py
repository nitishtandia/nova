import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import aiosqlite

from backend.config import DATABASE_PATH
from backend.memory.vector_memory import vector_memory


class KnowledgeEngine:
    """Index local documents into small, searchable chunks without sending them to a cloud service."""

    SUPPORTED_SUFFIXES = {".md", ".markdown", ".txt", ".pdf"}
    MAX_FILE_BYTES = 25 * 1024 * 1024
    CHUNK_SIZE = 1_200
    CHUNK_OVERLAP = 180

    def _validate_path(self, source_path: str) -> Path:
        path = Path(source_path).expanduser().resolve()
        if not path.is_file():
            raise ValueError("Choose a file that exists on the computer running Nova.")
        if path.suffix.lower() not in self.SUPPORTED_SUFFIXES:
            formats = ", ".join(sorted(self.SUPPORTED_SUFFIXES))
            raise ValueError(f"Unsupported file type. Supported formats: {formats}.")
        if path.stat().st_size > self.MAX_FILE_BYTES:
            raise ValueError("Files larger than 25 MB are not supported yet.")
        return path

    def _read_document(self, path: Path) -> List[Tuple[Optional[int], str]]:
        if path.suffix.lower() != ".pdf":
            try:
                return [(None, path.read_text(encoding="utf-8"))]
            except UnicodeDecodeError:
                return [(None, path.read_text(encoding="latin-1"))]

        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise ValueError("PDF indexing needs pypdf. Run ./start.sh again to install dependencies.") from exc

        reader = PdfReader(str(path))
        return [(number, page.extract_text() or "") for number, page in enumerate(reader.pages, start=1)]

    def _chunk_text(self, text: str) -> List[str]:
        text = " ".join(text.split())
        if not text:
            return []
        chunks = []
        start = 0
        while start < len(text):
            end = min(start + self.CHUNK_SIZE, len(text))
            if end < len(text):
                boundary = text.rfind(" ", start, end)
                if boundary > start + self.CHUNK_SIZE // 2:
                    end = boundary
            chunks.append(text[start:end].strip())
            if end == len(text):
                break
            start = max(end - self.CHUNK_OVERLAP, start + 1)
        return chunks

    async def index_file(self, source_path: str) -> Dict[str, Any]:
        path = self._validate_path(source_path)
        pages = self._read_document(path)
        chunks = [
            (page_number, chunk)
            for page_number, page_text in pages
            for chunk in self._chunk_text(page_text)
        ]
        if not chunks:
            raise ValueError("No readable text was found in this document.")

        embeddings = [await vector_memory.generate_embedding(chunk) for _, chunk in chunks]
        async with aiosqlite.connect(DATABASE_PATH) as db:
            await db.execute("PRAGMA foreign_keys = ON")
            await db.execute("DELETE FROM knowledge_documents WHERE source_path = ?", (str(path),))
            cursor = await db.execute(
                "INSERT INTO knowledge_documents (source_path, filename, file_type, chunk_count) VALUES (?, ?, ?, ?)",
                (str(path), path.name, path.suffix.lower().lstrip("."), len(chunks)),
            )
            document_id = cursor.lastrowid
            await db.executemany(
                "INSERT INTO knowledge_chunks (document_id, chunk_index, page_number, content, embedding_json) VALUES (?, ?, ?, ?, ?)",
                [
                    (document_id, index, page_number, content, json.dumps(embedding))
                    for index, ((page_number, content), embedding) in enumerate(zip(chunks, embeddings), start=1)
                ],
            )
            await db.commit()
        return {"success": True, "filename": path.name, "chunks_indexed": len(chunks), "message": f"Indexed '{path.name}' locally."}

    async def list_documents(self) -> List[Dict[str, Any]]:
        async with aiosqlite.connect(DATABASE_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT id, source_path, filename, file_type, indexed_at, chunk_count FROM knowledge_documents ORDER BY indexed_at DESC") as cursor:
                return [dict(row) for row in await cursor.fetchall()]

    async def search(self, query: str, limit: int = 8) -> List[Dict[str, Any]]:
        query = query.strip()
        if not query:
            return []
        query_embedding = await vector_memory.generate_embedding(query)
        query_words = set(query.lower().split())
        matches = []
        async with aiosqlite.connect(DATABASE_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("""
                SELECT d.filename, d.source_path, c.chunk_index, c.page_number, c.content, c.embedding_json
                FROM knowledge_chunks c JOIN knowledge_documents d ON d.id = c.document_id
            """) as cursor:
                for row in await cursor.fetchall():
                    embedding = json.loads(row["embedding_json"])
                    similarity = vector_memory.cosine_similarity(query_embedding, embedding)
                    overlap = sum(word in row["content"].lower() for word in query_words)
                    score = min(similarity + min(overlap * 0.15, 0.4), 1.0)
                    if score >= 0.15:
                        matches.append({
                            "filename": row["filename"], "source_path": row["source_path"],
                            "chunk_index": row["chunk_index"], "page_number": row["page_number"],
                            "content": row["content"], "match_percent": round(score * 100), "score": round(score, 3),
                        })
        return sorted(matches, key=lambda match: match["score"], reverse=True)[:limit]


knowledge_engine = KnowledgeEngine()
