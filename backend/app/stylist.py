from fastapi import APIRouter, HTTPException

from app.schemas import StylistRequest, StylistResponse
from app.stylist_agent import StylistGenerationError
from app.stylist_graph import run_stylist

router = APIRouter(prefix="/stylist", tags=["stylist"])


@router.post("/recommend", response_model=StylistResponse)
def recommend(req: StylistRequest) -> StylistResponse:
    try:
        return run_stylist(req.user_id, req.occasion, req.preferences.model_dump())
    except StylistGenerationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
