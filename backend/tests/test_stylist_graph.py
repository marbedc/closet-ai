import pytest

from app import stylist_graph
from app.schemas import OutfitItem
from app.stylist_agent import GeneratedOutfit

WARDROBE = [
    {"id": "shirt-1", "category": "Tops", "color": "red", "pattern": "Solid",
     "occasion": "Everyday", "image_url": "/uploads/shirt-1.jpg"},
    {"id": "pants-1", "category": "Bottoms", "color": "black", "pattern": "Solid",
     "occasion": "Everyday", "image_url": "/uploads/pants-1.jpg"},
    {"id": "shoes-1", "category": "Shoes", "color": "white", "pattern": "Solid",
     "occasion": "Everyday", "image_url": "/uploads/shoes-1.jpg"},
]


def outfit(*ids_and_roles):
    return GeneratedOutfit(
        items=[OutfitItem(item_id=i, role=r) for i, r in ids_and_roles],
        explanation="Test explanation.",
    )


GOOD = outfit(("shirt-1", "top"), ("pants-1", "bottom"), ("shoes-1", "shoes"))
BAD_FAKE_ID = outfit(("shirt-1", "top"), ("jacket-999", "outerwear"))


@pytest.fixture
def fake_gemini(monkeypatch):
    """Install a fake Gemini that returns queued outfits and counts calls."""
    class Fake:
        def __init__(self):
            self.queue = []
            self.calls = 0
            self.prompts = []

        def __call__(self, prompt):
            self.calls += 1
            self.prompts.append(prompt)
            return self.queue.pop(0)

    fake = Fake()
    monkeypatch.setattr(stylist_graph, "_call_gemini", fake)
    monkeypatch.setattr(stylist_graph, "search_wardrobe", lambda: list(WARDROBE))
    return fake


def run():
    return stylist_graph.run_stylist(1, "interview", {})


def test_valid_outfit_first_try(fake_gemini):
    fake_gemini.queue = [GOOD]
    result = run()
    assert fake_gemini.calls == 1
    assert not result.needs_clarification
    assert [i.item_id for i in result.outfits[0].items] == [
        "shirt-1", "pants-1", "shoes-1"]


def test_invalid_id_is_rejected_and_retried_once(fake_gemini):
    fake_gemini.queue = [BAD_FAKE_ID, GOOD]
    result = run()
    assert fake_gemini.calls == 2
    assert "Unknown item IDs" in fake_gemini.prompts[1]  # feedback was sent
    assert not result.needs_clarification
    assert [i.item_id for i in result.outfits[0].items] == [
        "shirt-1", "pants-1", "shoes-1"]


def test_two_invalid_answers_return_clarification(fake_gemini):
    fake_gemini.queue = [BAD_FAKE_ID, BAD_FAKE_ID]
    result = run()
    assert fake_gemini.calls == 2
    assert result.needs_clarification
    assert result.outfits == []
    assert result.clarification_question


def test_anti_hallucination_only_owned_items_returned(fake_gemini):
    fake_gemini.queue = [BAD_FAKE_ID, GOOD]
    result = run()
    owned = {w["id"] for w in WARDROBE}
    returned = {i.item_id for o in result.outfits for i in o.items}
    assert returned <= owned
    assert "jacket-999" not in returned


def test_roles_come_from_database_not_gemini(fake_gemini):
    fake_gemini.queue = [outfit(
        ("shirt-1", "banana"), ("pants-1", "banana"), ("shoes-1", "banana"))]
    result = run()
    assert [i.role for i in result.outfits[0].items] == ["top", "bottom", "shoes"]


def test_empty_wardrobe_skips_gemini(fake_gemini, monkeypatch):
    monkeypatch.setattr(stylist_graph, "search_wardrobe", lambda: [])
    result = run()
    assert fake_gemini.calls == 0
    assert result.needs_clarification


def test_missing_bottom_skips_gemini(fake_gemini, monkeypatch):
    monkeypatch.setattr(
        stylist_graph, "search_wardrobe", lambda: [WARDROBE[0], WARDROBE[2]])
    result = run()
    assert fake_gemini.calls == 0
    assert result.needs_clarification
