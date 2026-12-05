from fastapi import APIRouter, HTTPException

from app.schemas import Outfit, StylistRequest, StylistResponse
from app.stylist_agent import StylistGenerationError, recommend_outfit
from app.stylist_tools import search_wardrobe

router = APIRouter(prefix="/stylist", tags=["stylist"])


def _clarify(question: str) -> StylistResponse:
    return StylistResponse(
        outfits=[], needs_clarification=True, clarification_question=question
    )


@router.post("/recommend", response_model=StylistResponse)
def recommend(req: StylistRequest) -> StylistResponse:
    wardrobe = search_wardrobe()
    if not wardrobe:
        return _clarify("Your wardrobe is empty. Upload some clothing first.")

    cats = {item["category"] for item in wardrobe}
    if "Dresses" not in cats and not {"Tops", "Bottoms"} <= cats:
        return _clarify(
            "I need at least a top and bottom (or a dress). Can you add more items?"
        )

    try:
        outfit, errors = recommend_outfit(wardrobe, req.occasion, req.preferences)
    except StylistGenerationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    if outfit is None:
        return _clarify(
            "I couldn't build a valid outfit from your wardrobe. "
            "Try adding more items or a different occasion."
        )
    return StylistResponse(outfits=[Outfit(items=outfit.items, explanation=outfit.explanation)])
