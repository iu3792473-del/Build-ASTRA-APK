
import sqlite3
from datetime import datetime

try:
    from .config import DATABASE_PATH
except ImportError:
    from config import DATABASE_PATH


class AstraMemory:

    def __init__(self):
        self.db_path = DATABASE_PATH
        self.init_db()

    def connect(self):
        return sqlite3.connect(self.db_path)

    def init_db(self):
        with self.connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS astra_memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    category TEXT DEFAULT 'general',
                    created_at TEXT
                )
            """)
            conn.commit()

    def remember(self, content, category="general"):
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO astra_memories
                (content, category, created_at)
                VALUES (?, ?, ?)
                """,
                (
                    content,
                    category,
                    datetime.now().isoformat()
                )
            )
            conn.commit()

        return "Memory saved."

    def recall(self, keyword=None, limit=10):
        with self.connect() as conn:
            if keyword:
                rows = conn.execute(
                    """
                    SELECT id, content, category
                    FROM astra_memories
                    WHERE content LIKE ?
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (f"%{keyword}%", limit)
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, content, category
                    FROM astra_memories
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (limit,)
                ).fetchall()

        return rows

