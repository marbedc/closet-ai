import sqlite3
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from app import database

app = FastAPI(title="ClosetAI API")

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
IMAGE_EXTENSIONS = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/wardrobe")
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


@app.post("/wardrobe/upload", status_code=201)
async def upload_clothing_image(
    file: UploadFile | None = File(None),
    category: str | None = Form(None),
    color: str | None = Form(None),
    pattern: str | None = Form(None),
    occasion: str | None = Form(None),
):
    if file is None:
        return JSONResponse(
            status_code=400,
            content={
                "content_type": None,
                "size": 0,
                "message": "A clothing image file is required.",
            },
        )

    content_type = file.content_type or "application/octet-stream"
    contents = await file.read(MAX_UPLOAD_SIZE + 1)
    size = len(contents)

    if size == 0:
        return JSONResponse(
            status_code=400,
            content={
                "content_type": content_type,
                "size": size,
                "message": "The uploaded image is empty.",
            },
        )

    if size > MAX_UPLOAD_SIZE:
        return JSONResponse(
            status_code=413,
            content={
                "content_type": content_type,
                "size": size,
                "message": "Image exceeds the 10 MB upload limit.",
            },
        )

    extension = IMAGE_EXTENSIONS.get(content_type)
    if extension is None:
        return JSONResponse(
            status_code=400,
            content={
                "content_type": content_type,
                "size": size,
                "message": "Unsupported image type. Upload a JPG, PNG, or WebP image.",
            },
        )

    item_id = str(uuid4())
    saved_filename = f"{item_id}{extension}"
    saved_path = UPLOAD_DIR / saved_filename
    image_url = f"/uploads/{saved_filename}"

    try:
        saved_path.write_bytes(contents)
    except OSError:
        return JSONResponse(
            status_code=500,
            content={
                "content_type": content_type,
                "size": size,
                "message": "Could not save the uploaded image.",
            },
        )

    item = {
        "id": item_id,
        "filename": file.filename or saved_filename,
        "image_path": str(saved_path.resolve()),
        "image_url": image_url,
        "category": category,
        "color": color,
        "pattern": pattern,
        "occasion": occasion,
        "content_type": content_type,
        "size": size,
        "message": "Upload successful.",
    }
    try:
        database.save_wardrobe_item(item, DATABASE_PATH)
    except sqlite3.Error:
        saved_path.unlink()
        return JSONResponse(
            status_code=500,
            content={
                "content_type": content_type,
                "size": size,
                "message": "Could not save the item to the wardrobe database.",
            },
        )

    return item