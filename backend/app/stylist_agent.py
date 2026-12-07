import json
import logging
import os

from google import genai
from google.genai import errors, types
from pydantic import BaseModel

from app.schemas import OutfitItem, StylistPreferences
from app.stylist_tools import validate_outfit_items

logger = logging.getLogger(__name__)

# Frontend occasion -> wardrobe occasion label
OCCASION_MAP = {
    "casual": "Everyday",
    "class": "Everyday",
    "interview": "Work",
    "party": "Formal",
    "formal event": "Formal",
}

ROLE = {"Tops": "top", "Bottoms": "bottom", "Dresses": "dress",
        "Shoes": "shoes", "Outerwear": "outerwear",
        "Accessories": "accessory"}


class StylistGenerationError(Exception):
    pass


class GeneratedOutfit(BaseModel):
    items: list[OutfitItem]
    explanation: str


def _build_prompt(wardrobe, occasion, preferences, feedback):
    target = OCCASION_MAP.get(occasion.strip().casefold(), occasion)
    lines = [
        "You are a personal stylist. Build ONE outfit for the occasion below.",
        "Choose ONLY from the wardrobe items listed. Use each item's exact `id`.",

        #"Never invent items. An outfit is a top + bottom, or a dress, plus "
        #"optional shoes and optional outerwear. One item per category.",
        "Never invent items. An outfit is a top + bottom, or a dress. "
        "Always include one pair of shoes when suitable shoes are available "
        "in the wardrobe. Choose shoes that match the occasion, color, "
        "and style of the outfit. If no suitable shoes are available, "
        "an outfit without shoes is acceptable. "

        "Outerwear is optional. "
        "Include one suitable accessory when available and "
        "when it complements the outfit's occasion, color, and style. "
        "Accessories are optional if no suitable accessory is available. "
        "One item per category.",

       "Write a 1-2 sentence explanation describing the selected items. "
        "If a preferred color cannot be included because it is unavailable "
        "or unsuitable for the requested occasion, briefly explain why "
        "and provide an appropriate alternative.",

        #"You MUST return an outfit with at least one item. If no item is a "
        #"perfect match, choose the closest available items and say so in the "
        #"explanation.",
        "If suitable clothing is available, return a complete outfit. "
        "If no perfect match exists, choose a reasonable alternative "
        "that is still appropriate for the requested occasion. "
        "If no appropriate outfit can be created, return an empty "
        "outfits list, set needs_clarification to true, and explain "
        "what clothing the user needs to add."

        f"Occasion: {occasion}. Items tagged '{target}' fit best, but the "
        "tags are only a hint. Use color, pattern, and category too.",
        f"Preferred colors: {preferences.preferred_colors or 'none'}",
        f"Avoid colors: {preferences.avoid_colors or 'none'}",
        f"Style: {preferences.style or 'none'}",
        "Wardrobe (JSON):",
        json.dumps(wardrobe, indent=2),
    ]
    if feedback:
        lines.append(
            "Your previous answer was rejected for these reasons: "
            + "; ".join(feedback) + ". Fix them."
        )
    return "\n".join(lines)


def _call_gemini(prompt: str) -> GeneratedOutfit:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "").strip()
    if not api_key or not model:
        raise StylistGenerationError("Gemini is not configured.")

    client = genai.Client(api_key=api_key)
    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=GeneratedOutfit,
            ),
        )
    except errors.APIError as exc:
        logger.warning("Gemini error (%s): %s", exc.code, exc.message)
        raise StylistGenerationError("Gemini could not create an outfit.") from exc
    finally:
        client.close()

    if response.parsed is None:
        raise StylistGenerationError("Gemini returned no outfit.")
    return GeneratedOutfit.model_validate(response.parsed)


def recommend_outfit(wardrobe, occasion, preferences: StylistPreferences):
    """Return (outfit, errors). outfit is None if validation failed twice."""
    by_id = {item["id"]: item for item in wardrobe}
    feedback: list[str] = []
    for _attempt in range(2):  # first try + one retry
        outfit = _call_gemini(_build_prompt(wardrobe, occasion, preferences, feedback))
        ids = [i.item_id for i in outfit.items]
        feedback = validate_outfit_items(ids, wardrobe)
        if not feedback:
            for i in outfit.items:  # roles come from the database, not Gemini
                i.role = ROLE.get(by_id[i.item_id]["category"], i.role)
            return outfit, []
        logger.warning("Outfit rejected: %s", feedback)
    return None, feedback
