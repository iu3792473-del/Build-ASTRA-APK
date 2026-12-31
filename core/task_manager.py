
import sqlite3
from datetime import datetime

try:
    from .config import DATABASE_PATH
except ImportError:
    from config import DATABASE_PATH


class AstraTasks:

    def __init__(self):
        self.db_path = DATABASE_PATH
        self.init_db()

    def connect(self):
        return sqlite3.connect(self.db_path)

    def init_db(self):
        with self.connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS astra_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    created_at TEXT
                )
            """)
            conn.commit()

    def add(self, title):
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO astra_tasks
                (title, status, created_at)
                VALUES (?, ?, ?)
                """,
                (title, "pending", datetime.now().isoformat())
            )
            conn.commit()
            return cursor.lastrowid

    def list_tasks(self):
        with self.connect() as conn:
            return conn.execute("""
                SELECT id, title, status
                FROM astra_tasks
                ORDER BY id DESC
            """).fetchall()

    def update_status(self, task_id, new_status):
        allowed = {
            "pending": {"approved", "rejected", "cancelled"},
            "approved": {"in_progress", "cancelled"},
            "in_progress": {"completed", "failed"},
            "failed": {"pending", "cancelled"}
        }

        with self.connect() as conn:
            row = conn.execute(
                "SELECT status FROM astra_tasks WHERE id = ?",
                (task_id,)
            ).fetchone()

            if row is None:
                return False

            current = row[0]

            if new_status not in allowed.get(current, set()):
                return False

            conn.execute(
                "UPDATE astra_tasks SET status = ? WHERE id = ?",
                (new_status, task_id)
            )
            conn.commit()
            return True

