import sqlite3
from pathlib import Path
from typing import Sequence, List, Optional

from release_orchestrator.domain.models import (
    ReleaseExportBundle,
    ReleaseManifest,
)


class SQLiteReleaseRepository:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._ensure_tables()

    def _ensure_tables(self) -> None:
        cursor = self.conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS manifests (
                id TEXT PRIMARY KEY,
                content TEXT
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS exports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                release_id TEXT,
                content TEXT
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS artifacts (
                id TEXT PRIMARY KEY,
                release_id TEXT,
                content TEXT
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS channels (
                id TEXT PRIMARY KEY,
                content TEXT
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS changelog (
                id TEXT PRIMARY KEY,
                release_id TEXT,
                content TEXT
            )
            """
        )
        self.conn.commit()

    def _exec_many(self, sql: str, rows: Sequence[Sequence[str]]) -> None:
        if not rows:
            return
        self.conn.executemany(sql, rows)

    def save_manifest(self, manifest: ReleaseManifest) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT OR REPLACE INTO manifests VALUES (?, ?)",
                (manifest.id, manifest.model_dump_json()),
            )
            self._exec_many(
                "INSERT OR REPLACE INTO artifacts VALUES (?, ?, ?)",
                [(artifact.id, manifest.id, artifact.model_dump_json()) for artifact in manifest.artifacts],
            )
            self._exec_many(
                "INSERT OR REPLACE INTO changelog VALUES (?, ?, ?)",
                [(entry.id, manifest.id, entry.model_dump_json()) for entry in manifest.changelog],
            )
            self._exec_many(
                "INSERT OR REPLACE INTO channels VALUES (?, ?)",
                [(channel.id, channel.model_dump_json()) for channel in manifest.channels],
            )

    def get_manifest(self, release_id: str) -> Optional[ReleaseManifest]:
        row = self.conn.execute("SELECT content FROM manifests WHERE id = ?", (release_id,)).fetchone()
        if not row:
            return None
        return ReleaseManifest.model_validate_json(row["content"])

    def list_manifests(self) -> List[ReleaseManifest]:
        cursor = self.conn.execute("SELECT content FROM manifests ORDER BY ROWID DESC")
        return [ReleaseManifest.model_validate_json(row["content"]) for row in cursor]

    def save_export(self, bundle: ReleaseExportBundle) -> None:
        self.conn.execute(
            "INSERT INTO exports (release_id, content) VALUES (?, ?)",
            (bundle.release_id, bundle.model_dump_json()),
        )
        self.conn.commit()

    def list_exports(self, release_id: str) -> List[ReleaseExportBundle]:
        cursor = self.conn.execute(
            "SELECT content FROM exports WHERE release_id = ? ORDER BY id DESC", (release_id,)
        )
        return [ReleaseExportBundle.model_validate_json(row["content"]) for row in cursor]
