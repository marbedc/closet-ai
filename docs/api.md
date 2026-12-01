# ClosetAI API

Base URL during local development:

```text
http://127.0.0.1:8000
```

The API supports checking that the backend is running, uploading clothing, listing saved wardrobe items, editing item labels, and deleting wardrobe items.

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

Rows in the legacy `wardrobe_uploads` table are migrated into the canonical clothing-items table automatically, while the original records are retained. Older image files without a matching database row cannot be indexed automatically; re-upload those images to add them to the wardrobe.

## 3. List saved wardrobe items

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

## 4. Retrieve an uploaded image

```http
GET /uploads/{filename}
```

Returns the saved image file, or `404` if the image does not exist.

## 5. Update wardrobe item labels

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

## 6. Delete a wardrobe item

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

