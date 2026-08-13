import math
import json
import logging
import httpx
import aiosqlite
from typing import List, Dict, Any, Optional
from backend.config import DATABASE_PATH, OLLAMA_BASE_URL

logger = logging.getLogger("nova.memory.vector")

class VectorMemoryManager:
    def __init__(self, db_path: str = str(DATABASE_PATH), ollama_url: str = OLLAMA_BASE_URL):
        self.db_path = db_path
        self.ollama_url = ollama_url
        self._embedding_backend_available = True

    async def generate_embedding(self, text: str) -> List[float]:
        """Generate text vector embedding locally via Ollama or fallback TF-IDF vectorizer."""
        clean_text = text.strip()
        if not clean_text:
            return [0.0] * 128

        # 1. Try Ollama local embedding endpoint
        try:
            if not self._embedding_backend_available:
                return self._simple_hash_embedding(clean_text)
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(
                    f"{self.ollama_url}/api/embeddings",
                    json={"model": "llama3.2", "prompt": clean_text}
                )
                if resp.status_code == 200:
                    emb = resp.json().get("embedding", [])
                    if emb:
                        return emb
                self._embedding_backend_available = False
        except Exception as e:
            self._embedding_backend_available = False
            logger.debug(f"Ollama embedding endpoint fallback: {e}")

        # 2. Fast local fallback vectorizer (128-dim bag-of-words hash embedding)
        return self._simple_hash_embedding(clean_text)

    def _simple_hash_embedding(self, text: str, dims: int = 128) -> List[float]:
        """Fast fallback 128-dimensional normalized word hash vectorizer."""
        vec = [0.0] * dims
        words = text.lower().split()
        if not words:
            return vec
        for word in words:
            idx = abs(hash(word)) % dims
            vec[idx] += 1.0
        # Normalize vector
        magnitude = math.sqrt(sum(x * x for x in vec))
        if magnitude > 0:
            vec = [x / magnitude for x in vec]
        return vec

    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Compute cosine similarity between two float vectors."""
        if not vec1 or not vec2 or len(vec1) != len(vec2):
            # Equalize lengths if dimensions differ
            min_len = min(len(vec1), len(vec2))
            vec1 = vec1[:min_len]
            vec2 = vec2[:min_len]

        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        mag1 = math.sqrt(sum(a * a for a in vec1))
        mag2 = math.sqrt(sum(b * b for b in vec2))

        if mag1 == 0 or mag2 == 0:
            return 0.0
        return dot_product / (mag1 * mag2)

    async def store_memory(
        self,
        title: str,
        content: str,
        category: str = "general",
        tags: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Store a new note or context memory with vector embeddings."""
        embedding = await self.generate_embedding(f"{title} {content}")
        tags_str = ",".join(tags) if tags else ""

        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO vector_memories (category, title, content, embedding_json, tags)
                VALUES (?, ?, ?, ?, ?)
            """, (category, title, content, json.dumps(embedding), tags_str))
            await db.commit()
            memory_id = cursor.lastrowid

        return {
            "success": True,
            "id": memory_id,
            "title": title,
            "category": category,
            "message": f"Saved memory '{title}' successfully."
        }

    async def search_semantic(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Perform semantic vector similarity search against all stored memories."""
        query_embedding = await self.generate_embedding(query)
        query_words = set(query.lower().split())

        results = []
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT id, category, title, content, embedding_json, tags, created_at FROM vector_memories") as cursor:
                rows = await cursor.fetchall()
                for row in rows:
                    content_embedding = json.loads(row["embedding_json"]) if row["embedding_json"] else []
                    similarity = self.cosine_similarity(query_embedding, content_embedding)

                    # Hybrid bonus for exact keyword matches
                    text_all = f"{row['title']} {row['content']} {row['tags']}".lower()
                    overlap = sum(1 for w in query_words if w in text_all)
                    keyword_bonus = min(overlap * 0.15, 0.4)
                    
                    final_score = min(similarity + keyword_bonus, 1.0)
                    match_percent = round(final_score * 100)

                    if final_score > 0.15:
                        results.append({
                            "id": row["id"],
                            "category": row["category"],
                            "title": row["title"],
                            "content": row["content"],
                            "tags": row["tags"].split(",") if row["tags"] else [],
                            "similarity_score": round(final_score, 3),
                            "match_percent": match_percent,
                            "created_at": row["created_at"]
                        })

        results.sort(key=lambda x: x["similarity_score"], reverse=True)
        return results[:limit]

# Single instance
vector_memory = VectorMemoryManager()
