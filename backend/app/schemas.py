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