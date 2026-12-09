import sqlite3, json, os
DB_PATH = os.getenv("DEBUGGENIUS_DB", "debuggenius.db")

def init_db():
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            language TEXT NOT NULL, operation TEXT NOT NULL, summary TEXT NOT NULL,
            original_code TEXT NOT NULL, result_code TEXT NOT NULL, metrics_json TEXT NOT NULL)""")
        con.commit()

def add_history(language, operation, summary, original_code, result_code, metrics):
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute("INSERT INTO history(language,operation,summary,original_code,result_code,metrics_json) VALUES(?,?,?,?,?,?)",
            (language, operation, summary, original_code, result_code, json.dumps(metrics)))
        con.commit()
        return cur.lastrowid

def get_history(limit=50):
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute("SELECT * FROM history ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) | {"metrics": json.loads(r["metrics_json"])} for r in rows]
