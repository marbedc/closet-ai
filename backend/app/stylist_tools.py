from pathlib import Path
from typing import Any

from app import database

CORE = {"Tops", "Bottoms", "Dresses"}

CATEGORY_ALIASES = {
    "top": "Tops", "tops": "Tops", "shirt": "Tops", "shirts": "Tops",
    "bottom": "Bottoms", "bottoms": "Bottoms", "pants": "Bottoms",
    "jeans": "Bottoms", "shorts": "Bottoms", "skirt": "Bottoms",
    "dress": "Dresses", "dresses": "Dresses",
    "outerwear": "Outerwear", "jacket": "Outerwear", "coat": "Outerwear",
    "shoe": "Shoes", "shoes": "Shoes", "sneakers": "Shoes", "boots": "Shoes",
    "accessory": "Accessories", "accessories": "Accessories",
}

def normalize_category(value: str | None) -> str | None:
    if value is None:
        return None
    key = value.strip().casefold()
    return CATEGORY_ALIASES.get(key, value.strip())


def search_wardrobe(
    database_path: Path = database.DATABASE_PATH,
) -> list[dict[str, Any]]:
    """Return the user's active items with only the fields the agent needs."""
    items = database.list_wardrobe_items(database_path)
    return [
        {
            "id": i["id"],
            "category": normalize_category(i["category"]),            "color": i["color"],
            "pattern": i["pattern"],
            "occasion": i["occasion"],
            "image_url": i["image_url"],
        }
        for i in items
    ]


def validate_outfit_items(
    selected_ids: list[str], wardrobe: list[dict[str, Any]]
) -> list[str]:
    """Return a list of error strings. Empty list means the outfit is valid."""
    errors: list[str] = []
    by_id = {item["id"]: item for item in wardrobe}

    if not selected_ids:
        return ["Outfit has no items."]

    if len(set(selected_ids)) != len(selected_ids):
        errors.append("Duplicate item IDs.")

    unknown = [i for i in selected_ids if i not in by_id]
    if unknown:
        errors.append(f"Unknown item IDs: {unknown}")
        return errors

    cats = [by_id[i]["category"] for i in selected_ids]
    for cat in ("Tops", "Bottoms", "Dresses", "Shoes", "Outerwear", "Accessories"):
        if cats.count(cat) > 1:
            errors.append(f"More than one {cat} item.")
    if "Dresses" in cats and ("Tops" in cats or "Bottoms" in cats):
        errors.append("A dress can't be combined with a top or bottom.")
    if "Dresses" not in cats and not ("Tops" in cats and "Bottoms" in cats):
        errors.append("Outfit needs a top and bottom, or a dress.")
    return errors
