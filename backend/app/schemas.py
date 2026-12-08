from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ImageLabels(BaseModel):
    category: str | None
    color: str | None
    pattern: str | None
    occasion: str | None


class GeminiImageLabels(BaseModel):
    category: Literal[
        "Tops",
        "Bottoms",
        "Dresses",
        "Outerwear",
        "Shoes",
        "Accessories",
    ] | None = Field(description="Broad clothing category")
    color: str | None = Field(description="Main visible color")
    pattern: Literal["Solid", "Striped", "Floral", "Graphic", "Other"] | None = Field(
        description="Visible clothing pattern"
    )
    occasion: Literal[
        "Everyday",
        "Work",
        "Formal",
        "Exercise",
        "Vacation",
    ] | None = Field(description="Likely best-for occasion")


class ClothingItemUpdate(ImageLabels):
    model_config = ConfigDict(extra="forbid")


class ImageAnalysisConfirmation(ImageLabels):
    model_config = ConfigDict(extra="forbid")

    analysis_id: str


class ImageAnalysisResponse(BaseModel):
    analysis_id: str
    suggested_labels: GeminiImageLabels
    expires_in_seconds: int


class ClothingItemResponse(ImageLabels):
    id: str
    filename: str
    image_path: str
    image_url: str
    content_type: str | None
    size: int
    message: str


class StylistPreferences(BaseModel):
    preferred_colors: list[str] = []
    avoid_colors: list[str] = []
    style: str | None = None


class StylistRequest(BaseModel):
    user_id: int = 1
    occasion: str
    preferences: StylistPreferences = StylistPreferences()


class OutfitItem(BaseModel):
    item_id: str
    role: str


class Outfit(BaseModel):
    items: list[OutfitItem]
    explanation: str


class StylistResponse(BaseModel):
    outfits: list[Outfit]
    needs_clarification: bool = False
    clarification_question: str | None = None



class SaveOutfitRequest(BaseModel):
    user_id: int = 1
    occasion: str
    explanation: str = ""
    items: list[str] = Field(min_length=1)


class SavedOutfitResponse(BaseModel):
    id: int
    occasion: str
    explanation: str
    items: list[OutfitItem]
    message: str
