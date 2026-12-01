from contextlib import closing
import sqlite3
from pathlib import Path
from typing import Any


DATABASE_PATH = Path(__file__).resolve().parents[2] / "closetai.db"


def _connect(database_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS wardrobe_uploads (
            id TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            image_path TEXT NOT NULL,
            image_url TEXT NOT NULL,
            category TEXT,
            color TEXT,
            pattern TEXT,
            occasion TEXT,
            content_type TEXT NOT NULL,
            size INTEGER NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    return connection


def save_wardrobe_item(item: dict[str, Any], database_path: Path) -> None:
    with closing(_connect(database_path)) as connection:
        with connection:
            connection.execute(
                """
                INSERT INTO wardrobe_uploads (
                    id, filename, image_path, image_url, category, color, pattern,
                    occasion, content_type, size, message
                ) VALUES (
                    :id, :filename, :image_path, :image_url, :category, :color,
                    :pattern, :occasion, :content_type, :size, :message
                )
                """,
                item,
            )


def list_wardrobe_items(database_path: Path) -> list[dict[str, Any]]:
    with closing(_connect(database_path)) as connection:
        rows = connection.execute(
            """
            SELECT id, filename, image_path, image_url, category, color, pattern,
                   occasion, content_type, size, message
            FROM wardrobe_uploads
            ORDER BY created_at DESC, rowid DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]