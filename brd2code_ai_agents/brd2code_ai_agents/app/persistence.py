import json, os, sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(
 run_id TEXT PRIMARY KEY, brd_file TEXT, status TEXT NOT NULL, started_at TEXT NOT NULL,
 finished_at TEXT, model TEXT, brd_json TEXT, requirements_json TEXT, code TEXT, tests TEXT,
 execution_json TEXT, report_json TEXT, error TEXT);
"""

class Store:
    def __init__(self, path=None):
        self.path = path or os.getenv("DATABASE_PATH", "./brd2code.sqlite3")
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as c: c.executescript(SCHEMA)
    def connect(self):
        c = sqlite3.connect(self.path)
        c.execute("PRAGMA foreign_keys=ON")
        return c
    def create_run(self, run_id, brd_file, model):
        with self.connect() as c:
            c.execute("INSERT INTO runs(run_id,brd_file,status,started_at,model) VALUES(?,?,?,?,?)",
                      (run_id, brd_file, "running", datetime.now(timezone.utc).isoformat(), model))
    def update(self, run_id, **kwargs):
        if not kwargs: return
        keys = list(kwargs)
        vals = [json.dumps(v, ensure_ascii=False) if isinstance(v, (dict,list)) else v for v in kwargs.values()]
        sql = "UPDATE runs SET " + ", ".join(f"{k}=?" for k in keys) + " WHERE run_id=?"
        with self.connect() as c: c.execute(sql, vals + [run_id])
    def get(self, run_id):
        with self.connect() as c:
            c.row_factory = sqlite3.Row
            row = c.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
            return dict(row) if row else None
    def list_runs(self):
        with self.connect() as c:
            c.row_factory = sqlite3.Row
            return [dict(r) for r in c.execute("SELECT run_id,brd_file,status,started_at,finished_at FROM runs ORDER BY started_at DESC")]
