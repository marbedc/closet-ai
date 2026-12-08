from contextlib import closing
import sqlite3
from pathlib import Path
from typing import Any


DATABASE_PATH = Path(__file__).resolve().parents[2] / "closetai.db"
SCHEMA_PATH = Path(__file__).with_name("schema.sql")
LEGACY_UPLOADS_MIGRATION = 1

_WARDROBE_ITEM_SELECT = """
    SELECT item.public_id AS id, item.name AS filename, item.image_path,
           item.image_url, category.name AS category, color.name AS color,
           pattern.name AS pattern,
           (
               SELECT occasion.name
               FROM clothing_item_occasions AS item_occasion
               JOIN occasions AS occasion
                 ON occasion.id = item_occasion.occasion_id
               WHERE item_occasion.clothing_item_id = item.id
               ORDER BY occasion.id
               LIMIT 1
           ) AS occasion,
           item.content_type, COALESCE(item.file_size, 0) AS size,
           'Upload successful.' AS message
    FROM clothing_items AS item
    LEFT JOIN categories AS category ON category.id = item.category_id
    LEFT JOIN colors AS color ON color.id = item.color_id
    LEFT JOIN patterns AS pattern ON pattern.id = item.pattern_id
    WHERE item.user_id = ? AND item.status = 'active'
"""


def _connect(database_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    with connection:
        _ensure_upload_columns(connection)
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        migration_applied = connection.execute(
            "SELECT 1 FROM schema_migrations WHERE version = ?",
            (LEGACY_UPLOADS_MIGRATION,),
        ).fetchone()
        if migration_applied is None:
            _migrate_legacy_uploads(connection)
            connection.execute(
                "INSERT INTO schema_migrations (version) VALUES (?)",
                (LEGACY_UPLOADS_MIGRATION,),
            )
    return connection


def _ensure_upload_columns(connection: sqlite3.Connection) -> None:
    columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(clothing_items)")
    }
    if "public_id" not in columns:
        connection.execute("ALTER TABLE clothing_items ADD COLUMN public_id TEXT")
    if "content_type" not in columns:
        connection.execute("ALTER TABLE clothing_items ADD COLUMN content_type TEXT")
    if "file_size" not in columns:
        connection.execute("ALTER TABLE clothing_items ADD COLUMN file_size INTEGER")
    if "ai_occasion" not in columns:
        connection.execute("ALTER TABLE clothing_items ADD COLUMN ai_occasion TEXT")
    connection.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS idx_clothing_public_id
        ON clothing_items(public_id)
        """
    )


def _table_exists(connection: sqlite3.Connection, table_name: str) -> bool:
    return connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table_name,),
    ).fetchone() is not None


def _local_user_id(connection: sqlite3.Connection) -> int:
    connection.execute(
        "INSERT OR IGNORE INTO users (username) VALUES (?)",
        ("local-user",),
    )
    row = connection.execute(
        "SELECT id FROM users WHERE username = ?",
        ("local-user",),
    ).fetchone()
    return int(row["id"])


def _lookup_id(
    connection: sqlite3.Connection,
    table_name: str,
    value: str | None,
) -> int | None:
    if value is None or not value.strip():
        return None

    lookup_tables = {
        "categories": "category",
        "colors": "color",
        "patterns": "pattern",
        "occasions": "occasion",
    }
    if table_name not in lookup_tables:
        raise ValueError(f"Unsupported lookup table: {table_name}")

    label = value.strip()
    row = connection.execute(
        f"SELECT id FROM {table_name} WHERE name = ? COLLATE NOCASE",
        (label,),
    ).fetchone()
    if row is not None:
        return int(row["id"])

    cursor = connection.execute(
        f"INSERT INTO {table_name} (name) VALUES (?)",
        (label,),
    )
    return int(cursor.lastrowid)


def _add_occasion(
    connection: sqlite3.Connection,
    clothing_item_id: int,
    occasion: str | None,
) -> None:
    occasion_id = _lookup_id(connection, "occasions", occasion)
    if occasion_id is not None:
        connection.execute(
            """
            INSERT OR IGNORE INTO clothing_item_occasions (
                clothing_item_id, occasion_id
            ) VALUES (?, ?)
            """,
            (clothing_item_id, occasion_id),
        )


def _migrate_legacy_uploads(connection: sqlite3.Connection) -> None:
    if not _table_exists(connection, "wardrobe_uploads"):
        return

    user_id = _local_user_id(connection)
    legacy_items = connection.execute(
        """
        SELECT id, filename, image_path, image_url, category, color, pattern,
               occasion, content_type, size, created_at
        FROM wardrobe_uploads
        ORDER BY created_at, rowid
        """
    ).fetchall()
    for item in legacy_items:
        exists = connection.execute(
            "SELECT id FROM clothing_items WHERE public_id = ?",
            (item["id"],),
        ).fetchone()
        if exists is not None:
            continue

        cursor = connection.execute(
            """
            INSERT INTO clothing_items (
                public_id, user_id, name, image_path, image_url, category_id,
                color_id, pattern_id, content_type, file_size, metadata_source,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'manual', ?, ?)
            """,
            (
                item["id"],
                user_id,
                item["filename"],
                item["image_path"],
                item["image_url"],
                _lookup_id(connection, "categories", item["category"]),
                _lookup_id(connection, "colors", item["color"]),
                _lookup_id(connection, "patterns", item["pattern"]),
                item["content_type"],
                item["size"],
                item["created_at"],
                item["created_at"],
            ),
        )
        _add_occasion(connection, int(cursor.lastrowid), item["occasion"])


def save_wardrobe_item(
    item: dict[str, Any],
    database_path: Path,
    ai_labels: dict[str, str | None] | None = None,
) -> None:
    metadata_source = "manual"
    stored_ai_labels: dict[str, str | None] = {
        "category": None,
        "color": None,
        "pattern": None,
        "occasion": None,
    }
    if ai_labels is not None:
        stored_ai_labels = ai_labels
        metadata_source = "ai"
        for field in stored_ai_labels:
            final_label = (item[field] or "").strip().casefold()
            suggested_label = (stored_ai_labels[field] or "").strip().casefold()
            if final_label != suggested_label:
                metadata_source = "user_corrected"
                break

    with closing(_connect(database_path)) as connection:
        with connection:
            category_id = _lookup_id(connection, "categories", item["category"])
            color_id = _lookup_id(connection, "colors", item["color"])
            pattern_id = _lookup_id(connection, "patterns", item["pattern"])
            user_id = _local_user_id(connection)
            cursor = connection.execute(
                """
                INSERT INTO clothing_items (
                    public_id, user_id, name, image_path, image_url, category_id,
                    color_id, pattern_id, content_type, file_size, ai_category,
                    ai_color, ai_pattern, ai_occasion, metadata_source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item["id"],
                    user_id,
                    item["filename"],
                    item["image_path"],
                    item["image_url"],
                    category_id,
                    color_id,
                    pattern_id,
                    item["content_type"],
                    item["size"],
                    stored_ai_labels["category"],
                    stored_ai_labels["color"],
                    stored_ai_labels["pattern"],
                    stored_ai_labels["occasion"],
                    metadata_source,
                ),
            )
            _add_occasion(connection, int(cursor.lastrowid), item["occasion"])


def list_wardrobe_items(database_path: Path) -> list[dict[str, Any]]:
    with closing(_connect(database_path)) as connection:
        with connection:
            user_id = _local_user_id(connection)
            rows = connection.execute(
                _WARDROBE_ITEM_SELECT
                + " ORDER BY item.created_at DESC, item.id DESC",
                (user_id,),
            ).fetchall()

    return [dict(row) for row in rows]


def update_wardrobe_item(
    item_id: str,
    labels: dict[str, str | None],
    database_path: Path,
) -> dict[str, Any] | None:
    with closing(_connect(database_path)) as connection:
        with connection:
            user_id = _local_user_id(connection)
            row = connection.execute(
                """
                SELECT id FROM clothing_items
                WHERE public_id = ? AND user_id = ? AND status = 'active'
                """,
                (item_id, user_id),
            ).fetchone()
            if row is None:
                return None

            clothing_item_id = int(row["id"])
            connection.execute(
                """
                UPDATE clothing_items
                SET category_id = ?, color_id = ?, pattern_id = ?,
                    metadata_source = 'user_corrected',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    _lookup_id(connection, "categories", labels["category"]),
                    _lookup_id(connection, "colors", labels["color"]),
                    _lookup_id(connection, "patterns", labels["pattern"]),
                    clothing_item_id,
                ),
            )
            connection.execute(
                "DELETE FROM clothing_item_occasions WHERE clothing_item_id = ?",
                (clothing_item_id,),
            )
            _add_occasion(connection, clothing_item_id, labels["occasion"])
            updated_item = connection.execute(
                _WARDROBE_ITEM_SELECT + " AND item.public_id = ?",
                (user_id, item_id),
            ).fetchone()

    return dict(updated_item) if updated_item is not None else None


def get_wardrobe_image_path(item_id: str, database_path: Path) -> str | None:
    with closing(_connect(database_path)) as connection:
        with connection:
            row = connection.execute(
                """
                SELECT image_path FROM clothing_items
                WHERE public_id = ? AND user_id = ? AND status = 'active'
                """,
                (item_id, _local_user_id(connection)),
            ).fetchone()

    return str(row["image_path"]) if row is not None else None


def delete_wardrobe_item(item_id: str, database_path: Path) -> bool:
    with closing(_connect(database_path)) as connection:
        with connection:
            user_id = _local_user_id(connection)
            row = connection.execute(
                """
                SELECT id FROM clothing_items
                WHERE public_id = ? AND user_id = ? AND status = 'active'
                """,
                (item_id, user_id),
            ).fetchone()
            if row is None:
                return False

            connection.execute(
                "DELETE FROM clothing_items WHERE id = ?",
                (row["id"],),
            )

    return True


def save_outfit(
    occasion: str,
    explanation: str,
    items: list[tuple[str, str]],
    database_path: Path,
) -> int:
    """Save an outfit. items is a list of (public_id, role). Returns the outfit id."""
    with closing(_connect(database_path)) as connection:
        with connection:  # rolls back everything if any item is invalid
            user_id = _local_user_id(connection)
            cursor = connection.execute(
                """
                INSERT INTO outfits (user_id, name, description, occasion)
                VALUES (?, ?, ?, ?)
                """,
                (
                    user_id,
                    f"{occasion.strip().title()} outfit",
                    explanation,
                    occasion.strip(),
                ),
            )
            outfit_id = int(cursor.lastrowid)
            for order, (public_id, role) in enumerate(items):
                row = connection.execute(
                    """
                    SELECT id FROM clothing_items
                    WHERE public_id = ? AND user_id = ? AND status = 'active'
                    """,
                    (public_id, user_id),
                ).fetchone()
                if row is None:
                    raise ValueError(f"Unknown clothing item: {public_id}")
                connection.execute(
                    """
                    INSERT INTO outfit_items (
                        outfit_id, clothing_item_id, item_role, display_order
                    ) VALUES (?, ?, ?, ?)
                    """,
                    (outfit_id, int(row["id"]), role, order),
                )
    return outfit_id
