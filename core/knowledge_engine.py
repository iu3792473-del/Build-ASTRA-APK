import sqlite3
from datetime import datetime


class AstraKnowledgeEngine:

    def __init__(self, memory):
        self.db_path = memory.db_path
        self.init_db()

    def connect(self):
        return sqlite3.connect(self.db_path)

    def init_db(self):
        with self.connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS astra_knowledge (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    concept TEXT NOT NULL,
                    description TEXT NOT NULL,
                    category TEXT DEFAULT 'general',
                    created_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS astra_knowledge_links (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT NOT NULL,
                    relation TEXT NOT NULL,
                    target TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(source, relation, target)
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS astra_experiences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    status TEXT DEFAULT 'unverified',
                    created_at TEXT NOT NULL
                )
            """)
            conn.commit()

    def remember(self, concept, description, category="general"):
        if not concept.strip() or not description.strip():
            return {"status": "error", "message": "Concept and description required."}

        with self.connect() as conn:
            conn.execute(
                """INSERT INTO astra_knowledge
                (concept, description, category, created_at)
                VALUES (?, ?, ?, ?)""",
                (concept.strip(), description.strip(),
                 category, datetime.now().isoformat())
            )
            conn.commit()

        return {"status": "saved", "concept": concept.strip()}

    def link(self, source, relation, target):
        if not all(isinstance(x, str) and x.strip()
                   for x in (source, relation, target)):
            return {"status": "error", "message": "All link fields are required."}

        with self.connect() as conn:
            conn.execute(
                """INSERT OR IGNORE INTO astra_knowledge_links
                (source, relation, target, created_at)
                VALUES (?, ?, ?, ?)""",
                (source.strip(), relation.strip(), target.strip(),
                 datetime.now().isoformat())
            )
            conn.commit()

        return {
            "status": "linked",
            "source": source.strip(),
            "relation": relation.strip(),
            "target": target.strip()
        }

    def record_experience(self, task, outcome):
        if not task.strip() or not outcome.strip():
            return {"status": "error", "message": "Task and outcome required."}

        with self.connect() as conn:
            cursor = conn.execute(
                """INSERT INTO astra_experiences
                (task, outcome, status, created_at)
                VALUES (?, ?, 'unverified', ?)""",
                (task.strip(), outcome.strip(), datetime.now().isoformat())
            )
            conn.commit()
            experience_id = cursor.lastrowid

        return {
            "status": "recorded",
            "id": experience_id,
            "verification": "unverified"
        }

    def retrieve(self, query, limit=10):
        words = {
            word.lower().strip(".,?!:;()")
            for word in query.split() if len(word) > 2
        }

        with self.connect() as conn:
            facts = conn.execute(
                """SELECT id, concept, description, category
                FROM astra_knowledge ORDER BY id DESC LIMIT 500"""
            ).fetchall()

            links = conn.execute(
                """SELECT source, relation, target
                FROM astra_knowledge_links ORDER BY id DESC LIMIT 500"""
            ).fetchall()

            experiences = conn.execute(
                """SELECT id, task, outcome, status
                FROM astra_experiences ORDER BY id DESC LIMIT 200"""
            ).fetchall()

        scored = []
        for row in facts:
            text = (row[1] + " " + row[2] + " " + row[3]).lower()
            score = sum(1 for word in words if word in text)
            if score:
                scored.append((score, {
                    "id": row[0],
                    "concept": row[1],
                    "description": row[2],
                    "category": row[3]
                }))

        scored.sort(key=lambda item: item[0], reverse=True)
        selected = [item[1] for item in scored[:limit]]

        relevant_concepts = {
            item["concept"].lower() for item in selected
        }

        related_links = [
            {"source": s, "relation": r, "target": t}
            for s, r, t in links
            if s.lower() in relevant_concepts
            or t.lower() in relevant_concepts
        ][:limit]

        relevant_experiences = []
        for row in experiences:
            text = (row[1] + " " + row[2]).lower()
            if any(word in text for word in words):
                relevant_experiences.append({
                    "id": row[0],
                    "task": row[1],
                    "outcome": row[2],
                    "status": row[3]
                })
            if len(relevant_experiences) >= limit:
                break

        return {
            "facts": selected,
            "connections": related_links,
            "experiences": relevant_experiences
        }
