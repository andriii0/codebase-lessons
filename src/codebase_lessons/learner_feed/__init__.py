import secrets
import sqlite3
from contextlib import closing
from pathlib import Path

from ..course_publishing import Manifest


class ReaderStore:
    def __init__(self, path: Path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS instance (id INTEGER PRIMARY KEY, cookie_name TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS readers (
                    token TEXT PRIMARY KEY, build TEXT NOT NULL, position TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS understood (
                    token TEXT NOT NULL, lesson TEXT NOT NULL, PRIMARY KEY (token, lesson)
                );
            """)
            db.execute("INSERT OR IGNORE INTO instance VALUES (1, ?)", ("reader_" + secrets.token_hex(12),))
            self.cookie_name = db.execute("SELECT cookie_name FROM instance WHERE id = 1").fetchone()[0]

    def register(self, course: Manifest) -> str:
        token = secrets.token_urlsafe(32)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO readers VALUES (?, ?, ?)", (token, course.build, course.lessons[0].id))
        return token

    def build_for(self, token: str) -> str | None:
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT build FROM readers WHERE token = ?", (token,)).fetchone()
            return row[0] if row else None

    def progress(self, token: str | None) -> tuple[str, str, list[str]] | None:
        if token is None:
            return None
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("BEGIN")
            row = db.execute("SELECT build, position FROM readers WHERE token = ?", (token,)).fetchone()
            if row is None:
                return None
            lessons = db.execute("SELECT lesson FROM understood WHERE token = ? ORDER BY lesson", (token,))
            return row[0], row[1], [lesson for lesson, in lessons]

    def set_position(self, token: str, lesson: str) -> None:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE readers SET position = ? WHERE token = ?", (lesson, token))

    def mark_understood(self, token: str, lesson: str) -> None:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT OR IGNORE INTO understood VALUES (?, ?)", (token, lesson))
