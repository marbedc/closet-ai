from fastapi import APIRouter, HTTPException

from app import database
from app.schemas import OutfitItem, SaveOutfitRequest, SavedOutfitResponse
from app.stylist_agent import ROLE
from app.stylist_tools import search_wardrobe, validate_outfit_items

router = APIRouter(tags=["outfits"])


@router.post("/outfits", response_model=SavedOutfitResponse, status_code=201)
def save_outfit(req: SaveOutfitRequest) -> SavedOutfitResponse:
    wardrobe = search_wardrobe()
    errors = validate_outfit_items(req.items, wardrobe)
    if errors:
        raise HTTPException(status_code=422, detail=errors)

    by_id = {item["id"]: item for item in wardrobe}
    saved_items = [
        (i, ROLE.get(by_id[i]["category"], str(by_id[i]["category"]).lower()))
        for i in req.items
    ]
    try:
        outfit_id = database.save_outfit(
            req.occasion, req.explanation, saved_items, database.DATABASE_PATH
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=[str(exc)]) from exc

    return SavedOutfitResponse(
        id=outfit_id,
        occasion=req.occasion,
        explanation=req.explanation,
        items=[OutfitItem(item_id=i, role=r) for i, r in saved_items],
        message="Outfit saved.",
    )
