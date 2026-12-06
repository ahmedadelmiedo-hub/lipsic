import sqlite3
from pathlib import Path
from .config import settings


def connect() -> sqlite3.Connection:
    Path(settings.LIPSIC_DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(settings.LIPSIC_DATABASE_PATH, timeout=30)
    db.row_factory = sqlite3.Row
    return db


def initialize() -> None:
    with connect() as db:
        db.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY, status TEXT NOT NULL, progress INTEGER NOT NULL,
            stage TEXT NOT NULL, script TEXT, portrait_path TEXT NOT NULL,
            audio_path TEXT NOT NULL, output_path TEXT, error TEXT,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        )""")
        db.execute("""
        CREATE TABLE IF NOT EXISTS characters (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, portrait_path TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        db.commit()


def save_job(data: dict) -> None:
    fields = ["id","status","progress","stage","script","portrait_path","audio_path",
              "output_path","error","created_at","updated_at"]
    with connect() as db:
        db.execute(
            f"INSERT OR REPLACE INTO jobs ({','.join(fields)}) VALUES ({','.join('?' for _ in fields)})",
            [data.get(k) for k in fields],
        )
        db.commit()


def get_job(job_id: str):
    with connect() as db:
        row = db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        return dict(row) if row else None


def list_characters() -> list[dict]:
    with connect() as db:
        rows = db.execute("SELECT * FROM characters ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]


def save_character(data: dict) -> None:
    with connect() as db:
        db.execute(
            "INSERT INTO characters (id,name,portrait_path,created_at) VALUES (?,?,?,?)",
            (data["id"], data["name"], data["portrait_path"], data["created_at"]),
        )
        db.commit()
