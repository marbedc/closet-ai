from pydantic import BaseModel, ConfigDict


class ImageLabels(BaseModel):
    category: str | None
    color: str | None
    pattern: str | None
    occasion: str | None


class ClothingItemUpdate(ImageLabels):
    model_config = ConfigDict(extra="forbid")


class ClothingItemResponse(ImageLabels):
    id: str
    filename: str
    image_path: str
    image_url: str
    content_type: str | None
    size: int
    message: str