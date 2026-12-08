import sqlite3
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from starlette.concurrency import run_in_threadpool

from app import database
from app.image_analysis import (
    GeminiConfigurationError,
    GeminiResponseError,
    GeminiServiceError,
    analyze_clothing_image,
)
from app.image_staging import StagedImageStore, StagingCapacityError
from app.schemas import (
    ClothingItemResponse,
    ClothingItemUpdate,
    ImageAnalysisConfirmation,
    ImageAnalysisResponse,
)

from app.stylist import router as stylist_router
from app.outfits import router as outfits_router

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
app = FastAPI(title="ClosetAI API")
app.include_router(stylist_router)
app.include_router(outfits_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
DATABASE_PATH = database.DATABASE_PATH
MAX_UPLOAD_SIZE = 10 * 1024 * 1024
ANALYSIS_TTL_SECONDS = 600
MAX_PENDING_ANALYSES = 5
IMAGE_EXTENSIONS = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
pending_images = StagedImageStore(
    ttl_seconds=ANALYSIS_TTL_SECONDS,
    max_items=MAX_PENDING_ANALYSES,
)


class ImageUploadValidationError(Exception):
    def __init__(
        self,
        status_code: int,
        content_type: str | None,
        size: int,
        message: str,
    ):
        self.status_code = status_code
        self.content_type = content_type
        self.size = size
        self.message = message


async def _read_uploaded_image(
    file: UploadFile | None,
) -> tuple[bytes, str, str]:
    if file is None:
        raise ImageUploadValidationError(
            400, None, 0, "A clothing image file is required."
        )

    content_type = file.content_type or "application/octet-stream"
    contents = await file.read(MAX_UPLOAD_SIZE + 1)
    size = len(contents)
    if size == 0:
        raise ImageUploadValidationError(
            400, content_type, size, "The uploaded image is empty."
        )
    if size > MAX_UPLOAD_SIZE:
        raise ImageUploadValidationError(
            413,
            content_type,
            size,
            "Image exceeds the 10 MB upload limit.",
        )

    extension = IMAGE_EXTENSIONS.get(content_type)
    if extension is None:
        raise ImageUploadValidationError(
            400,
            content_type,
            size,
            "Unsupported image type. Upload a JPG, PNG, or WebP image.",
        )
    return contents, content_type, extension


def _upload_error_response(error: ImageUploadValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status_code,
        content={
            "content_type": error.content_type,
            "size": error.size,
            "message": error.message,
        },
    )


def _save_wardrobe_image(
    filename: str | None,
    contents: bytes,
    content_type: str,
    extension: str,
    labels: dict[str, str | None],
    ai_labels: dict[str, str | None] | None = None,
) -> dict | JSONResponse:
    item_id = str(uuid4())
    saved_filename = f"{item_id}{extension}"
    saved_path = UPLOAD_DIR / saved_filename
    try:
        saved_path.write_bytes(contents)
    except OSError:
        return JSONResponse(
            status_code=500,
            content={
                "content_type": content_type,
                "size": len(contents),
                "message": "Could not save the uploaded image.",
            },
        )

    item = {
        "id": item_id,
        "filename": filename or saved_filename,
        "image_path": str(saved_path.resolve()),
        "image_url": f"/uploads/{saved_filename}",
        **labels,
        "content_type": content_type,
        "size": len(contents),
        "message": "Upload successful.",
    }
    try:
        if ai_labels is None:
            database.save_wardrobe_item(item, DATABASE_PATH)
        else:
            database.save_wardrobe_item(
                item,
                DATABASE_PATH,
                ai_labels=ai_labels,
            )
    except sqlite3.Error:
        try:
            saved_path.unlink()
        except OSError:
            message = (
                "Could not save the item to the wardrobe database, and the uploaded "
                "image could not be removed."
            )
        else:
            message = "Could not save the item to the wardrobe database."
        return JSONResponse(
            status_code=500,
            content={
                "content_type": content_type,
                "size": len(contents),
                "message": message,
            },
        )
    return item


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/wardrobe", response_model=list[ClothingItemResponse])
def get_wardrobe_items():
    try:
        return database.list_wardrobe_items(DATABASE_PATH)
    except sqlite3.Error:
        return JSONResponse(
            status_code=500,
            content={"message": "Could not load wardrobe items from the database."},
        )


@app.get("/uploads/{filename}")
def get_uploaded_image(filename: str):
    image_path = (UPLOAD_DIR / filename).resolve()
    if image_path.parent != UPLOAD_DIR.resolve() or not image_path.is_file():
        return JSONResponse(status_code=404, content={"message": "Image not found."})

    return FileResponse(image_path)


def _resolve_uploaded_image(image_path: str) -> Path:
    resolved_path = Path(image_path).resolve()
    if resolved_path.parent != UPLOAD_DIR.resolve():
        raise ValueError("The stored image is outside the uploads directory.")
    return resolved_path


@app.put("/wardrobe/items/{item_id}", response_model=ClothingItemResponse)
def update_wardrobe_item(item_id: str, updates: ClothingItemUpdate):
    try:
        item = database.update_wardrobe_item(
            item_id,
            updates.model_dump(),
            DATABASE_PATH,
        )
    except sqlite3.Error:
        return JSONResponse(
            status_code=500,
            content={"message": "Could not update the wardrobe item."},
        )

    if item is None:
        return JSONResponse(
            status_code=404,
            content={"message": "Wardrobe item not found."},
        )
    return item


@app.delete("/wardrobe/items/{item_id}", status_code=204, response_class=Response)
def delete_wardrobe_item(item_id: str):
    try:
        stored_image_path = database.get_wardrobe_image_path(item_id, DATABASE_PATH)
    except sqlite3.Error:
        return JSONResponse(
            status_code=500,
            content={"message": "Could not load the wardrobe item for deletion."},
        )
    if stored_image_path is None:
        return JSONResponse(
            status_code=404,
            content={"message": "Wardrobe item not found."},
        )

    try:
        image_path = _resolve_uploaded_image(stored_image_path)
    except OSError:
        return JSONResponse(
            status_code=500,
            content={"message": "Could not resolve the stored wardrobe image path."},
        )
    except ValueError:
        return JSONResponse(
            status_code=500,
            content={"message": "The stored image path is outside the uploads directory."},
        )

    try:
        if image_path.is_file():
            image_path.unlink()
    except OSError:
        return JSONResponse(
            status_code=500,
            content={"message": "Could not delete the wardrobe image; the item was not removed."},
        )

    try:
        deleted = database.delete_wardrobe_item(item_id, DATABASE_PATH)
    except sqlite3.Error:
        return JSONResponse(
            status_code=500,
            content={
                "message": (
                    "The image was deleted, but the wardrobe item could not be "
                    "removed from the database."
                )
            },
        )
    if not deleted:
        return JSONResponse(
            status_code=404,
            content={"message": "Wardrobe item not found."},
        )
    return Response(status_code=204)


@app.post(
    "/wardrobe/analyze",
    response_model=ImageAnalysisResponse,
)
async def analyze_wardrobe_image(file: UploadFile | None = File(None)):
    try:
        contents, content_type, _ = await _read_uploaded_image(file)
    except ImageUploadValidationError as error:
        return _upload_error_response(error)

    try:
        suggested_labels = await run_in_threadpool(
            analyze_clothing_image,
            contents,
            content_type,
        )
    except GeminiConfigurationError:
        return JSONResponse(
            status_code=503,
            content={
                "message": (
                    "Image analysis is unavailable because Gemini is not configured. "
                    "You can continue manually."
                )
            },
        )
    except GeminiServiceError:
        return JSONResponse(
            status_code=502,
            content={
                "message": (
                    "Gemini could not analyze this image. Retry or continue manually."
                )
            },
        )
    except GeminiResponseError:
        return JSONResponse(
            status_code=502,
            content={
                "message": (
                    "Gemini returned invalid clothing labels. Retry or continue "
                    "manually."
                )
            },
        )

    try:
        analysis_id = pending_images.add(
            filename=file.filename or "clothing-image",
            content_type=content_type,
            contents=contents,
            suggested_labels=suggested_labels,
        )
    except StagingCapacityError:
        return JSONResponse(
            status_code=429,
            content={
                "message": (
                    "Too many images are awaiting confirmation. Finish or discard "
                    "an analysis, then try again."
                )
            },
        )

    return {
        "analysis_id": analysis_id,
        "suggested_labels": suggested_labels,
        "expires_in_seconds": ANALYSIS_TTL_SECONDS,
    }


@app.delete(
    "/wardrobe/analysis/{analysis_id}",
    status_code=204,
    response_class=Response,
)
def discard_wardrobe_analysis(analysis_id: str):
    if not pending_images.discard(analysis_id):
        return JSONResponse(
            status_code=404,
            content={"message": "Analysis not found or already expired."},
        )
    return Response(status_code=204)


@app.post(
    "/wardrobe/confirm",
    status_code=201,
    response_model=ClothingItemResponse,
)
def confirm_wardrobe_image(confirmation: ImageAnalysisConfirmation):
    staged_image = pending_images.take(confirmation.analysis_id)
    if staged_image is None:
        return JSONResponse(
            status_code=404,
            content={
                "message": (
                    "Analysis not found or expired. Analyze the image again to save it."
                )
            },
        )

    item = _save_wardrobe_image(
        filename=staged_image.filename,
        contents=staged_image.contents,
        content_type=staged_image.content_type,
        extension=IMAGE_EXTENSIONS[staged_image.content_type],
        labels=confirmation.model_dump(exclude={"analysis_id"}),
        ai_labels=staged_image.suggested_labels.model_dump(),
    )
    return item


@app.post(
    "/wardrobe/upload",
    status_code=201,
    response_model=ClothingItemResponse,
)
async def upload_clothing_image(
    file: UploadFile | None = File(None),
    category: str | None = Form(None),
    color: str | None = Form(None),
    pattern: str | None = Form(None),
    occasion: str | None = Form(None),
):
    try:
        contents, content_type, extension = await _read_uploaded_image(file)
    except ImageUploadValidationError as error:
        return _upload_error_response(error)

    return _save_wardrobe_image(
        filename=file.filename if file is not None else None,
        contents=contents,
        content_type=content_type,
        extension=extension,
        labels={
            "category": category,
            "color": color,
            "pattern": pattern,
            "occasion": occasion,
        },
    )