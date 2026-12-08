import sqlite3

from fastapi.testclient import TestClient
import pytest

from app import database, main
from app.image_analysis import GeminiConfigurationError
from app.image_staging import StagedImageStore
from app.schemas import GeminiImageLabels


client = TestClient(main.app)


@pytest.fixture
def isolated_storage(tmp_path, monkeypatch):
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    monkeypatch.setattr(main, "UPLOAD_DIR", upload_dir)
    monkeypatch.setattr(main, "DATABASE_PATH", tmp_path / "closetai.db")
    monkeypatch.setattr(
        main,
        "pending_images",
        StagedImageStore(
            ttl_seconds=main.ANALYSIS_TTL_SECONDS,
            max_items=main.MAX_PENDING_ANALYSES,
        ),
    )
    return upload_dir


def test_upload_returns_file_details_and_form_metadata(isolated_storage):

    response = client.post(
        "/wardrobe/upload",
        files={"file": ("shirt.png", b"sample image", "image/png")},
        data={
            "category": "Tops",
            "color": "blue",
            "pattern": "Solid",
            "occasion": "Everyday",
        },
    )

    assert response.status_code == 201
    result = response.json()
    assert result["content_type"] == "image/png"
    assert result["size"] == len(b"sample image")
    assert result["message"] == "Upload successful."
    assert result["category"] == "Tops"
    assert result["color"] == "blue"
    assert result["pattern"] == "Solid"
    assert result["occasion"] == "Everyday"
    assert (isolated_storage / f"{result['id']}.png").read_bytes() == b"sample image"


def test_upload_rejects_unsupported_content_type(isolated_storage):
    response = client.post(
        "/wardrobe/upload",
        files={"file": ("shirt.gif", b"sample image", "image/gif")},
    )

    assert response.status_code == 400
    result = response.json()
    assert result["content_type"] == "image/gif"
    assert result["size"] == len(b"sample image")
    assert "Unsupported image type" in result["message"]
    assert list(isolated_storage.iterdir()) == []


def test_upload_requires_a_file(isolated_storage):
    response = client.post("/wardrobe/upload")

    assert response.status_code == 400
    assert response.json() == {
        "content_type": None,
        "size": 0,
        "message": "A clothing image file is required.",
    }


def test_upload_rejects_images_over_size_limit(isolated_storage):
    response = client.post(
        "/wardrobe/upload",
        files={
            "file": (
                "shirt.png",
                b"x" * (main.MAX_UPLOAD_SIZE + 1),
                "image/png",
            )
        },
    )

    assert response.status_code == 413
    result = response.json()
    assert result["content_type"] == "image/png"
    assert result["size"] == main.MAX_UPLOAD_SIZE + 1
    assert "10 MB" in result["message"]
    assert list(isolated_storage.iterdir()) == []


def test_analysis_waits_for_confirmation_and_saves_corrected_labels(
    isolated_storage,
    monkeypatch,
):
    suggestions = GeminiImageLabels(
        category="Tops",
        color="blue",
        pattern="Striped",
        occasion="Work",
    )
    monkeypatch.setattr(
        main,
        "analyze_clothing_image",
        lambda _image, _content_type: suggestions,
    )

    analysis_response = client.post(
        "/wardrobe/analyze",
        files={"file": ("shirt.png", b"sample image", "image/png")},
    )

    assert analysis_response.status_code == 200
    analysis = analysis_response.json()
    assert analysis["suggested_labels"] == suggestions.model_dump()
    assert analysis["expires_in_seconds"] == main.ANALYSIS_TTL_SECONDS
    assert client.get("/wardrobe").json() == []
    assert list(isolated_storage.iterdir()) == []

    confirmation_response = client.post(
        "/wardrobe/confirm",
        json={
            "analysis_id": analysis["analysis_id"],
            "category": "Tops",
            "color": "navy",
            "pattern": "Striped",
            "occasion": "Work",
        },
    )

    assert confirmation_response.status_code == 201
    item = confirmation_response.json()
    assert item["color"] == "navy"
    assert (isolated_storage / f"{item['id']}.png").read_bytes() == b"sample image"
    with database._connect(main.DATABASE_PATH) as connection:
        row = connection.execute(
            """
            SELECT ai_category, ai_color, ai_pattern, ai_occasion, metadata_source
            FROM clothing_items WHERE public_id = ?
            """,
            (item["id"],),
        ).fetchone()
        assert row["ai_category"] == "Tops"
        assert row["ai_color"] == "blue"
        assert row["ai_pattern"] == "Striped"
        assert row["ai_occasion"] == "Work"
        assert row["metadata_source"] == "user_corrected"

    repeated_confirmation = client.post(
        "/wardrobe/confirm",
        json={
            "analysis_id": analysis["analysis_id"],
            "category": "Tops",
            "color": "navy",
            "pattern": "Striped",
            "occasion": "Work",
        },
    )
    assert repeated_confirmation.status_code == 404


def test_analysis_configuration_failure_does_not_stage_or_save_image(
    isolated_storage,
    monkeypatch,
):
    def fail_analysis(_image, _content_type):
        raise GeminiConfigurationError("Gemini is not configured.")

    monkeypatch.setattr(main, "analyze_clothing_image", fail_analysis)
    response = client.post(
        "/wardrobe/analyze",
        files={"file": ("shirt.png", b"sample image", "image/png")},
    )

    assert response.status_code == 503
    assert "continue manually" in response.json()["message"]
    assert client.get("/wardrobe").json() == []
    assert list(isolated_storage.iterdir()) == []


def test_confirming_unchanged_suggestions_marks_metadata_as_ai(
    isolated_storage,
    monkeypatch,
):
    suggestions = GeminiImageLabels(
        category="Tops",
        color="blue",
        pattern="Solid",
        occasion="Everyday",
    )
    monkeypatch.setattr(
        main,
        "analyze_clothing_image",
        lambda _image, _content_type: suggestions,
    )
    analysis_response = client.post(
        "/wardrobe/analyze",
        files={"file": ("shirt.png", b"sample image", "image/png")},
    )
    analysis_id = analysis_response.json()["analysis_id"]

    response = client.post(
        "/wardrobe/confirm",
        json={
            "analysis_id": analysis_id,
            **suggestions.model_dump(),
        },
    )

    assert response.status_code == 201
    with database._connect(main.DATABASE_PATH) as connection:
        row = connection.execute(
            "SELECT metadata_source FROM clothing_items WHERE public_id = ?",
            (response.json()["id"],),
        ).fetchone()
        assert row["metadata_source"] == "ai"


def test_discarding_analysis_prevents_later_confirmation(
    isolated_storage,
    monkeypatch,
):
    monkeypatch.setattr(
        main,
        "analyze_clothing_image",
        lambda _image, _content_type: GeminiImageLabels(
            category="Tops",
            color="blue",
            pattern="Solid",
            occasion="Everyday",
        ),
    )
    analysis_response = client.post(
        "/wardrobe/analyze",
        files={"file": ("shirt.png", b"sample image", "image/png")},
    )
    analysis_id = analysis_response.json()["analysis_id"]

    discard_response = client.delete(f"/wardrobe/analysis/{analysis_id}")
    confirm_response = client.post(
        "/wardrobe/confirm",
        json={
            "analysis_id": analysis_id,
            "category": "Tops",
            "color": "blue",
            "pattern": "Solid",
            "occasion": "Everyday",
        },
    )

    assert discard_response.status_code == 204
    assert confirm_response.status_code == 404
    assert client.get("/wardrobe").json() == []
    assert list(isolated_storage.iterdir()) == []


def test_expired_analysis_cannot_be_confirmed(isolated_storage, monkeypatch):
    monkeypatch.setattr(
        main,
        "pending_images",
        StagedImageStore(ttl_seconds=0, max_items=5),
    )
    monkeypatch.setattr(
        main,
        "analyze_clothing_image",
        lambda _image, _content_type: GeminiImageLabels(
            category=None,
            color=None,
            pattern=None,
            occasion=None,
        ),
    )
    analysis_response = client.post(
        "/wardrobe/analyze",
        files={"file": ("shirt.png", b"sample image", "image/png")},
    )
    analysis_id = analysis_response.json()["analysis_id"]

    response = client.post(
        "/wardrobe/confirm",
        json={
            "analysis_id": analysis_id,
            "category": None,
            "color": None,
            "pattern": None,
            "occasion": None,
        },
    )

    assert response.status_code == 404
    assert client.get("/wardrobe").json() == []
    assert list(isolated_storage.iterdir()) == []


def test_upload_returns_message_when_image_cannot_be_saved(tmp_path, monkeypatch):
    upload_dir = tmp_path / "uploads"
    upload_dir.write_text("not a directory")
    monkeypatch.setattr(main, "UPLOAD_DIR", upload_dir)

    response = client.post(
        "/wardrobe/upload",
        files={"file": ("shirt.png", b"sample image", "image/png")},
    )

    assert response.status_code == 500
    result = response.json()
    assert result["content_type"] == "image/png"
    assert result["size"] == len(b"sample image")
    assert result["message"] == "Could not save the uploaded image."


def test_wardrobe_items_and_images_persist_after_upload(isolated_storage):
    upload_response = client.post(
        "/wardrobe/upload",
        files={"file": ("shirt.png", b"persistent image", "image/png")},
        data={"category": "Tops", "color": "blue"},
    )
    assert upload_response.status_code == 201

    wardrobe_response = client.get("/wardrobe")
    assert wardrobe_response.status_code == 200
    items = wardrobe_response.json()
    assert len(items) == 1
    assert items[0]["id"] == upload_response.json()["id"]
    assert items[0]["category"] == "Tops"
    assert items[0]["color"] == "blue"

    image_response = client.get(items[0]["image_url"])
    assert image_response.status_code == 200
    assert image_response.content == b"persistent image"
    assert image_response.headers["content-type"] == "image/png"

    with database._connect(main.DATABASE_PATH) as connection:
        row = connection.execute(
            """
            SELECT item.public_id, item.name, item.content_type, item.file_size,
                   category.name AS category, color.name AS color
            FROM clothing_items AS item
            LEFT JOIN categories AS category ON category.id = item.category_id
            LEFT JOIN colors AS color ON color.id = item.color_id
            """
        ).fetchone()
        assert row["public_id"] == upload_response.json()["id"]
        assert row["name"] == "shirt.png"
        assert row["content_type"] == "image/png"
        assert row["file_size"] == len(b"persistent image")
        assert row["category"] == "Tops"
        assert row["color"] == "blue"


def test_legacy_uploads_migrate_without_being_deleted(tmp_path, monkeypatch):
    database_path = tmp_path / "closetai.db"
    monkeypatch.setattr(main, "DATABASE_PATH", database_path)
    with sqlite3.connect(database_path) as connection:
        legacy_schema = (
            database.SCHEMA_PATH.read_text(encoding="utf-8")
            .replace("    public_id TEXT UNIQUE,\n", "")
            .replace("    content_type TEXT,\n    file_size INTEGER,\n", "")
            .replace("    ai_occasion TEXT,\n", "")
        )
        connection.executescript(legacy_schema)
        connection.execute(
            """
            CREATE TABLE wardrobe_uploads (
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
        connection.execute(
            """
            INSERT INTO wardrobe_uploads (
                id, filename, image_path, image_url, category, color, pattern,
                occasion, content_type, size, message
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "legacy-item-id",
                "legacy.png",
                str(tmp_path / "legacy.png"),
                "/uploads/legacy-item-id.png",
                "Dresses",
                "beige",
                "Floral",
                "Everyday",
                "image/png",
                123,
                "Upload successful.",
            ),
        )

    items = database.list_wardrobe_items(database_path)

    assert len(items) == 1
    assert items[0]["id"] == "legacy-item-id"
    assert items[0]["filename"] == "legacy.png"
    assert items[0]["category"] == "Dresses"
    assert items[0]["color"] == "beige"
    assert items[0]["pattern"] == "floral"
    assert items[0]["occasion"] == "Everyday"
    assert items[0]["content_type"] == "image/png"
    assert items[0]["size"] == 123
    assert database.list_wardrobe_items(database_path) == items
    with sqlite3.connect(database_path) as connection:
        assert "ai_occasion" in {
            row[1] for row in connection.execute("PRAGMA table_info(clothing_items)")
        }
        assert connection.execute(
            "SELECT COUNT(*) FROM wardrobe_uploads"
        ).fetchone()[0] == 1
        assert connection.execute(
            "SELECT COUNT(*) FROM clothing_items"
        ).fetchone()[0] == 1


def test_update_wardrobe_item_changes_labels(isolated_storage):
    upload_response = client.post(
        "/wardrobe/upload",
        files={"file": ("shirt.png", b"image", "image/png")},
        data={"category": "Tops", "color": "blue", "pattern": "Solid"},
    )
    item_id = upload_response.json()["id"]

    response = client.put(
        f"/wardrobe/items/{item_id}",
        json={
            "category": "Shoes",
            "color": "black",
            "pattern": "Striped",
            "occasion": "Work",
        },
    )

    assert response.status_code == 200
    result = response.json()
    assert result["id"] == item_id
    assert result["category"] == "shoes"
    assert result["color"] == "black"
    assert result["pattern"] == "striped"
    assert result["occasion"] == "Work"
    assert client.get("/wardrobe").json() == [result]

    cleared_response = client.put(
        f"/wardrobe/items/{item_id}",
        json={
            "category": None,
            "color": None,
            "pattern": None,
            "occasion": None,
        },
    )
    assert cleared_response.status_code == 200
    assert cleared_response.json()["category"] is None
    assert cleared_response.json()["color"] is None
    assert cleared_response.json()["pattern"] is None
    assert cleared_response.json()["occasion"] is None

    with database._connect(main.DATABASE_PATH) as connection:
        row = connection.execute(
            "SELECT metadata_source FROM clothing_items WHERE public_id = ?",
            (item_id,),
        ).fetchone()
        assert row["metadata_source"] == "user_corrected"


def test_update_missing_wardrobe_item_returns_404(isolated_storage):
    response = client.put(
        "/wardrobe/items/missing-item",
        json={
            "category": None,
            "color": None,
            "pattern": None,
            "occasion": None,
        },
    )

    assert response.status_code == 404


def test_update_requires_all_label_fields(isolated_storage):
    response = client.put(
        "/wardrobe/items/some-item",
        json={"category": "Tops"},
    )

    assert response.status_code == 422


def test_delete_wardrobe_item_removes_record_and_image(isolated_storage):
    upload_response = client.post(
        "/wardrobe/upload",
        files={"file": ("shirt.png", b"image", "image/png")},
    )
    item = upload_response.json()
    image_path = isolated_storage / f"{item['id']}.png"
    assert image_path.is_file()

    response = client.delete(f"/wardrobe/items/{item['id']}")

    assert response.status_code == 204
    assert not image_path.exists()
    assert client.get("/wardrobe").json() == []
    assert client.get(item["image_url"]).status_code == 404
    assert client.delete(f"/wardrobe/items/{item['id']}").status_code == 404


def test_delete_rejects_image_path_outside_upload_directory(isolated_storage, tmp_path):
    upload_response = client.post(
        "/wardrobe/upload",
        files={"file": ("shirt.png", b"image", "image/png")},
    )
    item_id = upload_response.json()["id"]
    external_image = tmp_path / "outside.png"
    external_image.write_bytes(b"keep")
    with database._connect(main.DATABASE_PATH) as connection:
        connection.execute(
            "UPDATE clothing_items SET image_path = ? WHERE public_id = ?",
            (str(external_image), item_id),
        )

    response = client.delete(f"/wardrobe/items/{item_id}")

    assert response.status_code == 500
    assert external_image.read_bytes() == b"keep"
    assert len(client.get("/wardrobe").json()) == 1
