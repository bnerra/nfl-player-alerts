import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "alerts.db"


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.execute("""
        CREATE TABLE IF NOT EXISTS sent_alerts (
            user       TEXT NOT NULL,
            article_id INTEGER NOT NULL,
            published  TEXT NOT NULL,
            PRIMARY KEY (user, article_id)
        )
    """)
    return db


def get_sent_version(db: sqlite3.Connection, user: str, article_id: int) -> None:
    row = db.execute(
        "SELECT published FROM sent_alerts WHERE user = ? AND article_id = ?",
        (user, article_id),
    ).fetchone()
    return row[0] if row else None


def mark_sent(db: sqlite3.Connection, user: str, article_id: int, published: str) -> None:
    db.execute(
        "INSERT OR REPLACE INTO sent_alerts (user, article_id, published) VALUES (?, ?, ?)",
        (user, article_id, published),
    )
    db.commit()