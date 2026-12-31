import time
import sqlite3
import tempfile
from pathlib import Path

class AstraBenchmark:
    def run(self):
        start = time.perf_counter()
        value = 0
        for i in range(300000):
            value += (i * 7) % 101
        cpu_time = time.perf_counter() - start

        db_time = None
        try:
            with tempfile.TemporaryDirectory() as folder:
                db = sqlite3.connect(str(Path(folder) / "bench.db"))
                db.execute("CREATE TABLE sample (id INTEGER, value TEXT)")
                db.executemany(
                    "INSERT INTO sample VALUES (?, ?)",
                    ((i, str(i)) for i in range(3000))
                )
                db.commit()
                db.execute("SELECT COUNT(*) FROM sample").fetchone()
                db.close()
                db_time = round(time.perf_counter() - start - cpu_time, 4)
        except Exception:
            db_time = None

        return {
            "status": "completed",
            "python_cpu_test_seconds": round(cpu_time, 4),
            "sqlite_test_seconds": db_time,
            "operations": 300000,
            "sqlite_rows": 3000,
            "checksum": value,
            "note": "Microbenchmark only; not a direct LLM tokens-per-second measurement."
        }
