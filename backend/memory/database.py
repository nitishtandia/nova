import sqlite3
import aiosqlite
import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from backend.config import DATABASE_PATH

logger = logging.getLogger("nova.memory")

class MemoryManager:
    def __init__(self, db_path: str = str(DATABASE_PATH)):
        self.db_path = db_path

    async def init_db(self):
        """Initialize database schema including conversations, facts, and vector memory tables."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    metadata TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                );
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS user_facts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL DEFAULT 'general',
                    fact_key TEXT UNIQUE NOT NULL,
                    fact_value TEXT NOT NULL,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS vector_memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL DEFAULT 'general',
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    embedding_json TEXT,
                    tags TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS system_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    level TEXT NOT NULL,
                    source TEXT NOT NULL,
                    message TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                );
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_path TEXT UNIQUE NOT NULL,
                    filename TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    indexed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    chunk_count INTEGER NOT NULL DEFAULT 0
                );
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    document_id INTEGER NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    page_number INTEGER,
                    content TEXT NOT NULL,
                    embedding_json TEXT NOT NULL,
                    FOREIGN KEY(document_id) REFERENCES knowledge_documents(id) ON DELETE CASCADE
                );
            """)
            await db.commit()
            logger.info("Memory database schema (including vector tables) initialized.")

    async def add_message(self, session_id: str, role: str, content: str, metadata: Optional[Dict[str, Any]] = None):
        """Add a conversation message to history."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO conversations (session_id, role, content, metadata) VALUES (?, ?, ?, ?)",
                (session_id, role, content, json.dumps(metadata) if metadata else None)
            )
            await db.commit()

    async def get_recent_history(self, session_id: str = "default", limit: int = 20) -> List[Dict[str, Any]]:
        """Retrieve recent conversation history for context."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT role, content, metadata, timestamp FROM conversations WHERE session_id = ? ORDER BY id DESC LIMIT ?",
                (session_id, limit)
            ) as cursor:
                rows = await cursor.fetchall()
                history = []
                for row in reversed(rows):
                    history.append({
                        "role": row["role"],
                        "content": row["content"],
                        "metadata": json.loads(row["metadata"]) if row["metadata"] else None,
                        "timestamp": row["timestamp"]
                    })
                return history

    async def save_fact(self, key: str, value: str, category: str = "general"):
        """Store or update a key user fact or preference."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO user_facts (category, fact_key, fact_value, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(fact_key) DO UPDATE SET
                    fact_value = excluded.fact_value,
                    category = excluded.category,
                    updated_at = CURRENT_TIMESTAMP
            """, (category, key, value))
            await db.commit()

    async def get_facts(self) -> List[Dict[str, Any]]:
        """Retrieve all stored user facts."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT category, fact_key, fact_value, updated_at FROM user_facts ORDER BY category, fact_key") as cursor:
                rows = await cursor.fetchall()
                return [{"category": row["category"], "key": row["fact_key"], "value": row["fact_value"], "updated_at": row["updated_at"]} for row in rows]

    async def clear_history(self, session_id: str = "default"):
        """Clear conversation history for a given session."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM conversations WHERE session_id = ?", (session_id,))
            await db.commit()

# Single instance
memory_db = MemoryManager()
