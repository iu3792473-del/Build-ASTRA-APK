
import os
import sqlite3
from datetime import datetime

class Astra:
    def __init__(self):
        self.name = "ASTRA"
        self.version = "0.1"
        self.database = "memory/astra.db"
        os.makedirs("memory", exist_ok=True)
        self.setup_memory()

    def setup_memory(self):
        with sqlite3.connect(self.database) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)

    def remember(self, text):
        with sqlite3.connect(self.database) as db:
            db.execute(
                "INSERT INTO memories (content, created_at) VALUES (?, ?)",
                (text, datetime.now().isoformat())
            )
        return "Memory saved successfully."

    def recall(self):
        with sqlite3.connect(self.database) as db:
            rows = db.execute(
                "SELECT id, content FROM memories ORDER BY id"
            ).fetchall()
        return rows

    def process(self, command):
        command = command.strip()

        if command.lower() == "status":
            return f"{self.name} v{self.version} is online."

        if command.lower().startswith("remember "):
            content = command[9:].strip()
            if not content:
                return "Please provide something to remember."
            return self.remember(content)

        if command.lower() == "memory":
            memories = self.recall()
            if not memories:
                return "No memories saved yet."
            return "\n".join(
                f"{item[0]}. {item[1]}" for item in memories
            )

        if command.lower() == "help":
            return "Commands: status, remember [text], memory, exit"

        return "I received your instruction. AI Brain is not connected yet."

def main():
    astra = Astra()

    print("=" * 35)
    print("       ASTRA AI CORE")
    print("       VERSION 0.1")
    print("=" * 35)
    print("System initialized successfully.")
    print("Type help to see commands.")

    while True:
        try:
            command = input("\nYou: ")

            if command.strip().lower() == "exit":
                print("ASTRA shutting down.")
                break

            print("ASTRA:", astra.process(command))

        except KeyboardInterrupt:
            print("\nASTRA shutting down.")
            break

if __name__ == "__main__":
    main()



