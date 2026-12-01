from fastapi.testclient import TestClient
import pytest

from app import main


client = TestClient(main.app)


@pytest.fixture
def isolated_storage(tmp_path, monkeypatch):
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    monkeypatch.setattr(main, "UPLOAD_DIR", upload_dir)
    monkeypatch.setattr(main, "DATABASE_PATH", tmp_path / "closetai.db")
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
