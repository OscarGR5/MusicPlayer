"""Small SQLite index. Each connection belongs to the thread that creates it."""

import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Song:
    id: int
    folder_id: int
    path: str
    title: str
    artist: str
    album: str
    duration: float
    mtime_ns: int
    size: int
    artwork_path: str | None
    available: bool = True
    added_at_ns: int | None = None
    estimated_added_at_ns: int | None = None

    @property
    def date_added_ns(self):
        if self.added_at_ns is not None:
            return self.added_at_ns
        if self.estimated_added_at_ns is not None:
            return self.estimated_added_at_ns
        return self.mtime_ns


class LibraryDatabase:
    def __init__(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path, timeout=5)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("PRAGMA journal_mode = WAL")
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS folders (
                id INTEGER PRIMARY KEY,
                path TEXT NOT NULL UNIQUE
            );
            CREATE TABLE IF NOT EXISTS songs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                folder_id INTEGER NOT NULL REFERENCES folders(id),
                path TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                artist TEXT NOT NULL,
                album TEXT NOT NULL,
                duration REAL NOT NULL,
                mtime_ns INTEGER NOT NULL,
                size INTEGER NOT NULL,
                artwork_path TEXT,
                available INTEGER NOT NULL DEFAULT 1,
                added_at_ns INTEGER,
                estimated_added_at_ns INTEGER
            );
        """)
        # Keep legacy IDs and track exact import dates separately from estimates.
        migrations = {
            "available": "INTEGER NOT NULL DEFAULT 1",
            "added_at_ns": "INTEGER",
            "estimated_added_at_ns": "INTEGER",
        }
        columns = self._song_columns()
        if migrations.keys() - columns:
            with self.connection:
                self.connection.execute("BEGIN IMMEDIATE")
                columns = self._song_columns()
                for name in migrations.keys() - columns:
                    self.connection.execute(f"ALTER TABLE songs ADD COLUMN {name} {migrations[name]}")

    def _song_columns(self):
        return {row["name"] for row in self.connection.execute("PRAGMA table_info(songs)")}

    def configure_default_folder(self, folder):
        if not self.folders():
            self.connection.execute("INSERT INTO folders(path) VALUES (?)", (str(Path(folder).expanduser().resolve()),))
            self.connection.commit()

    def folders(self):
        return self.connection.execute("SELECT id, path FROM folders ORDER BY id").fetchall()

    def songs(self, include_unavailable=False):
        where = "" if include_unavailable else " WHERE available = 1"
        return [Song(**dict(row)) for row in self.connection.execute("SELECT * FROM songs" + where + " ORDER BY id")]

    def song_at_path(self, path):
        row = self.connection.execute("SELECT * FROM songs WHERE path = ?", (str(Path(path).resolve()),)).fetchone()
        return Song(**dict(row)) if row else None

    def upsert(self, folder_id, path, metadata, stat, artwork_path):
        self.connection.execute("""
            INSERT INTO songs(folder_id, path, title, artist, album, duration, mtime_ns, size, artwork_path, added_at_ns)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(path) DO UPDATE SET
                folder_id=excluded.folder_id, title=excluded.title,
                artist=excluded.artist, album=excluded.album, duration=excluded.duration,
                mtime_ns=excluded.mtime_ns, size=excluded.size, artwork_path=excluded.artwork_path, available=1
        """, (folder_id, str(path), metadata.title, metadata.artist, metadata.album,
              metadata.duration, stat.st_mtime_ns, stat.st_size, artwork_path, time.time_ns()))
        row = self.connection.execute("SELECT * FROM songs WHERE path = ?", (str(path),)).fetchone()
        return Song(**dict(row))

    def estimate_date_added(self, song_id, timestamp):
        self.connection.execute("""
            UPDATE songs SET estimated_added_at_ns = ?
            WHERE id = ? AND added_at_ns IS NULL AND estimated_added_at_ns IS NULL
        """, (timestamp, song_id))
        row = self.connection.execute("SELECT * FROM songs WHERE id = ?", (song_id,)).fetchone()
        return Song(**dict(row))

    def remove(self, ids):
        # Remove from the active index, retaining identities referenced by history.
        self.connection.executemany("UPDATE songs SET available = 0 WHERE id = ?", ((id_,) for id_ in ids))

    def restore(self, song_id):
        self.connection.execute("UPDATE songs SET available = 1 WHERE id = ?", (song_id,))
        row = self.connection.execute("SELECT * FROM songs WHERE id = ?", (song_id,)).fetchone()
        return Song(**dict(row))

    def commit(self):
        self.connection.commit()

    def close(self):
        self.connection.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        if exc_type is None:
            self.commit()
        self.close()
