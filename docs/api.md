# ClosetAI API

Base URL during local development:

```text
http://127.0.0.1:8000
```

The API currently supports checking that the backend is running, uploading clothing with its metadata, and listing saved wardrobe items.

## 1. Health check

```http
GET /health
```

Use this endpoint to verify that the FastAPI server is running.

### Response `200 OK`

```json
{
  "status": "ok"
}
```

## 2. Upload a clothing item

```http
POST /wardrobe/upload
Content-Type: multipart/form-data
```

Uploads one clothing image and saves it in the backend's uploads directory. The file field must be named `file`. JPG, PNG, and WebP images up to 10 MB are accepted.

### Form fields

| Field | Type | Required | Description |
|---|---|---:|---|
| `file` | file | Yes | Clothing image in JPG, PNG, or WebP format. |
| `category` | string | No | Clothing category selected by the user. |
| `color` | string | No | Main color selected by the user. |
| `pattern` | string | No | Clothing pattern selected by the user. |
| `occasion` | string | No | Occasion selected by the user. |

### Example request

```bash
curl -X POST "http://127.0.0.1:8000/wardrobe/upload" \
  -F "file=@shirt.jpg" \
  -F "category=Tops" \
  -F "color=blue" \
  -F "pattern=Solid" \
  -F "occasion=Everyday"
```

### Response `201 Created`

```json
{
  "id": "generated-item-id",
  "filename": "shirt.jpg",
  "image_path": "<backend>/uploads/generated-file-name.jpg",
  "image_url": "/uploads/generated-file-name.jpg",
  "category": "Tops",
  "color": "blue",
  "pattern": "Solid",
  "occasion": "Everyday",
  "content_type": "image/jpeg",
  "size": 123456,
  "message": "Upload successful."
}
```

### Possible errors

| Status | Meaning |
|---:|---|
| `400` | A file is missing or empty, or the uploaded file is not a supported image type. |
| `413` | The uploaded image exceeds 10 MB. |
| `500` | The server could not save the image or its wardrobe record. Error responses include `content_type`, `size`, and a `message`. |

Uploads created before wardrobe persistence was added are not automatically indexed; their metadata was not saved. Re-upload those items to add them to the persistent wardrobe.

## 3. List saved wardrobe items

```http
GET /wardrobe
```

Returns uploaded wardrobe items in newest-first order. Item metadata is stored in the local SQLite database, and each `image_url` can be used to retrieve its saved image.

### Response `200 OK`

```json
[
  {
    "id": "generated-item-id",
    "filename": "shirt.jpg",
    "image_path": "<backend>/uploads/generated-file-name.jpg",
    "image_url": "/uploads/generated-file-name.jpg",
    "category": "Tops",
    "color": "blue",
    "pattern": "Solid",
    "occasion": "Everyday",
    "content_type": "image/jpeg",
    "size": 123456,
    "message": "Upload successful."
  }
]
```

An empty wardrobe returns `[]`.

## 4. Retrieve an uploaded image

```http
GET /uploads/{filename}
```

Returns the saved image file, or `404` if the image does not exist.

## Frontend integration

The React frontend should use the API base URL from an environment variable rather than repeating the URL throughout the code.

Example frontend environment file:

```text
VITE_API_BASE_URL=http://127.0.0.1:8000
```

The frontend API helpers in `frontend/src/services/api.js` use the following base URL setting:

```javascript
const API_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
```

Do not manually set the `Content-Type` header when sending `FormData`; the browser adds the correct multipart boundary automatically.

## CORS

During local development, the backend must allow requests from the Vite development server:

```text
http://localhost:5173
```

The allowed frontend origin should be restricted to the real deployed frontend URL before production deployment.

## Week 1 acceptance criteria

- `GET /health` returns `{ "status": "ok" }`.
- A user can upload one clothing image from the React interface.
- The backend returns the newly created item with an ID, saved image path, metadata, content type, size, and success message.
- `GET /wardrobe` returns the saved items after a page reload or backend restart.
- The wardrobe gallery loads saved items and images from the backend.
- API keys and other secrets are not included in requests, source code, or GitHub commits.

