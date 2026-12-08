from fastapi.testclient import TestClient

from app import outfits
from app.main import app

client = TestClient(app)

WARDROBE = [
    {"id": "t1", "category": "Tops"},
    {"id": "b1", "category": "Bottoms"},
    {"id": "s1", "category": "Shoes"},
]


def test_save_valid_outfit(monkeypatch):
    saved = {}
    monkeypatch.setattr(outfits, "search_wardrobe", lambda: WARDROBE)

    def fake_save(occasion, explanation, items, path):
        saved["items"] = items
        return 7

    monkeypatch.setattr(outfits.database, "save_outfit", fake_save)
    res = client.post("/outfits", json={
        "occasion": "interview", "explanation": "x", "items": ["t1", "b1", "s1"]})
    assert res.status_code == 201
    assert res.json()["id"] == 7
    assert [i[0] for i in saved["items"]] == ["t1", "b1", "s1"]


def test_save_rejects_unknown_item(monkeypatch):
    monkeypatch.setattr(outfits, "search_wardrobe", lambda: WARDROBE)
    called = []
    monkeypatch.setattr(
        outfits.database, "save_outfit", lambda *a: called.append(1) or 1)
    res = client.post("/outfits", json={
        "occasion": "interview", "items": ["t1", "fake-id"]})
    assert res.status_code == 422
    assert called == []
