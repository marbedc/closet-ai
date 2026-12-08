# ClosetAI API

Base URL during local development:

```text
http://127.0.0.1:8000
```

The API supports checking that the backend is running, analyzing clothing images with Gemini, confirming labels, manually uploading as a fallback, listing saved wardrobe items, editing item labels, and deleting wardrobe items.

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

## 2. Analyze a clothing image

```http
POST /wardrobe/analyze
Content-Type: multipart/form-data
```

The file field must be named `file`. JPG, PNG, and WebP images up to 10 MB are accepted. When Gemini is configured, the backend analyzes the image and returns suggested category, color, pattern, and best-for occasion labels. The image and suggestions are held temporarily in backend memory; this request does not write an image file or create a wardrobe database row.

Staged analyses expire after 10 minutes and are limited to five per backend process. A server restart clears any pending analyses. The API key remains on the backend in `GEMINI_API_KEY`; the frontend never receives it.

### Response `200 OK`

```json
{
  "analysis_id": "temporary-analysis-id",
  "suggested_labels": {
    "category": "Tops",
    "color": "blue",
    "pattern": "Striped",
    "occasion": "Everyday"
  },
  "expires_in_seconds": 600
}
```

### Possible errors

| Status | Meaning |
|---:|---|
| `400` | A file is missing or empty, or the uploaded file is not a supported image type. |
| `413` | The uploaded image exceeds 10 MB. |
| `429` | The temporary analysis store is full. Finish or discard a pending analysis, or try again later. |
| `502` | Gemini failed or returned labels that did not match the expected schema. |
| `503` | Gemini is not configured. Use the manual upload endpoint instead. |

## 3. Confirm suggested labels and save

```http
POST /wardrobe/confirm
Content-Type: application/json
```

Review or correct the suggested labels, then submit all four label fields with the `analysis_id`. Only this request saves the staged image and final labels. The original AI suggestions are retained separately in the clothing-item record.

### Example request

```json
{
  "analysis_id": "temporary-analysis-id",
  "category": "Tops",
  "color": "navy",
  "pattern": "Striped",
  "occasion": "Work"
}
```

### Response `201 Created`

Returns the saved wardrobe item using the response shape shown for manual upload.

| Status | Meaning |
|---:|---|
| `404` | The analysis does not exist, expired, or was already confirmed. Analyze the image again. |
| `422` | A required label field is missing or has an invalid value type. |
| `500` | The image or wardrobe record could not be saved. |

## 4. Discard a pending analysis

```http
DELETE /wardrobe/analysis/{analysis_id}
```

Removes the staged image and suggestions without saving them.

### Response `204 No Content`

| Status | Meaning |
|---:|---|
| `404` | The analysis does not exist or has already expired. |

## 5. Manually upload a clothing item

```http
POST /wardrobe/upload
Content-Type: multipart/form-data
```

Uploads one clothing image and saves it in the backend's uploads directory using the labels provided by the caller. This endpoint remains available when the user prefers manual labels or Gemini is unavailable. The file field must be named `file`. JPG, PNG, and WebP images up to 10 MB are accepted.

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

Rows in the legacy `wardrobe_uploads` table are migrated into the canonical clothing-items table automatically, while the original records are retained. Older image files without a matching database row cannot be indexed automatically; re-upload those images to add them to the wardrobe.

## 6. List saved wardrobe items

```http
GET /wardrobe
```

Returns active wardrobe items in newest-first order. Item metadata is stored in the local SQLite database, and each `image_url` can be used to retrieve its saved image.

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

## 7. Retrieve an uploaded image

```http
GET /uploads/{filename}
```

Returns the saved image file, or `404` if the image does not exist.

## 8. Update wardrobe item labels

```http
PUT /wardrobe/items/{item_id}
Content-Type: application/json
```

Updates the item's category, color, pattern, and best-for occasion. All four fields are required; send `null` or an empty string to clear a label.

### Example request

```json
{
  "category": "Tops",
  "color": "blue",
  "pattern": "Striped",
  "occasion": "Work"
}
```

### Response `200 OK`

Returns the updated wardrobe item using the same response shape as `GET /wardrobe`.

| Status | Meaning |
|---:|---|
| `404` | No active wardrobe item with that ID exists. |
| `422` | The request is missing a required label field, contains an unexpected field, or has an invalid value type. |
| `500` | The item could not be updated. |

## 9. Delete a wardrobe item

```http
DELETE /wardrobe/items/{item_id}
```

Permanently removes the wardrobe item, its uploaded image, and its links to saved outfits and recommendations.

### Response `204 No Content`

The item was deleted successfully. There is no response body.

| Status | Meaning |
|---:|---|
| `404` | No active wardrobe item with that ID exists. |
| `500` | The item or image could not be deleted. The response message describes partial cleanup failures. |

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

