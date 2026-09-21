"""Append-only local registry for A5 PPTX artifacts."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from urban_renewal_agent.multi_agent.ppt_artifacts import PptArtifactManifest


class PptArtifactStore:
    """Persist immutable public metadata, never a client-provided filesystem path."""

    def __init__(self, database_path: Path) -> None:
        self._path = database_path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS a5_ppt_artifacts "
                "(artifact_id TEXT PRIMARY KEY, payload TEXT NOT NULL)"
            )

    def save(self, manifest: PptArtifactManifest) -> None:
        with self._connect() as connection:
            try:
                connection.execute(
                    "INSERT INTO a5_ppt_artifacts (artifact_id, payload) VALUES (?, ?)",
                    (manifest.artifact_id, json.dumps(manifest.public_dict(), sort_keys=True)),
                )
            except sqlite3.IntegrityError as error:
                raise ValueError("PPT artifact already exists and cannot be overwritten") from error

    def get(self, artifact_id: str) -> PptArtifactManifest | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT payload FROM a5_ppt_artifacts WHERE artifact_id = ?", (artifact_id,)
            ).fetchone()
        return None if row is None else PptArtifactManifest(**json.loads(str(row[0])))

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._path)
