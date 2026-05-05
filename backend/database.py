import sqlite3
import json
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "history.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at  TEXT NOT NULL,
            input_type  TEXT NOT NULL,
            input_text  TEXT NOT NULL,
            source_url  TEXT,
            verdict     TEXT NOT NULL,
            confidence  INTEGER NOT NULL,
            summary     TEXT,
            reasons     TEXT,
            red_flags   TEXT,
            recommendation TEXT,
            model_results  TEXT,
            models_used    INTEGER
        )
    """)
    conn.commit()
    conn.close()

def save_analysis(input_type: str, input_text: str, result: dict, source_url: str = None):
    conn = get_connection()
    conn.execute("""
        INSERT INTO history (
            created_at, input_type, input_text, source_url,
            verdict, confidence, summary, reasons, red_flags,
            recommendation, model_results, models_used
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        input_type,
        input_text[:300],
        source_url,
        result.get("verdict", "UNCERTAIN"),
        result.get("confidence", 50),
        result.get("summary", ""),
        json.dumps(result.get("reasons", [])),
        json.dumps(result.get("red_flags", [])),
        result.get("recommendation", ""),
        json.dumps(result.get("model_results", [])),
        result.get("models_used", 0)
    ))
    conn.commit()
    conn.close()

def get_history(limit: int = 20) -> list:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM history ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    results = []
    for row in rows:
        r = dict(row)
        r["reasons"]      = json.loads(r["reasons"] or "[]")
        r["red_flags"]    = json.loads(r["red_flags"] or "[]")
        r["model_results"]= json.loads(r["model_results"] or "[]")
        results.append(r)
    return results

def delete_history_item(item_id: int) -> bool:
    conn = get_connection()
    cursor = conn.execute("DELETE FROM history WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    return cursor.rowcount > 0

def clear_all_history():
    conn = get_connection()
    conn.execute("DELETE FROM history")
    conn.commit()
    conn.close()

# Auto-init on import
init_db()
