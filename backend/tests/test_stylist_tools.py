from app.stylist_tools import normalize_category, validate_outfit_items

WARDROBE = [
    {"id": "t1", "category": "Tops"},
    {"id": "t2", "category": "Tops"},
    {"id": "b1", "category": "Bottoms"},
    {"id": "d1", "category": "Dresses"},
    {"id": "s1", "category": "Shoes"},
]


def test_valid_top_bottom_shoes():
    assert validate_outfit_items(["t1", "b1", "s1"], WARDROBE) == []


def test_valid_dress():
    assert validate_outfit_items(["d1", "s1"], WARDROBE) == []


def test_unknown_id_rejected():
    errors = validate_outfit_items(["t1", "fake-id"], WARDROBE)
    assert any("Unknown" in e for e in errors)


def test_duplicate_id_rejected():
    errors = validate_outfit_items(["t1", "t1", "b1"], WARDROBE)
    assert any("Duplicate" in e for e in errors)


def test_two_tops_rejected():
    errors = validate_outfit_items(["t1", "t2", "b1"], WARDROBE)
    assert any("More than one Tops" in e for e in errors)


def test_dress_with_top_rejected():
    assert validate_outfit_items(["d1", "t1"], WARDROBE)


def test_top_only_rejected():
    assert validate_outfit_items(["t1"], WARDROBE)


def test_empty_selection_rejected():
    assert validate_outfit_items([], WARDROBE)


def test_normalize_category():
    assert normalize_category("shoes") == "Shoes"
    assert normalize_category(" Sneakers ") == "Shoes"
    assert normalize_category("Tops") == "Tops"
    assert normalize_category(None) is None
