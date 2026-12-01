const API_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export async function checkBackend() {
  const response = await fetch(`${API_URL}/health`);
  if (!response.ok) {
    throw new Error("Could not reach the backend.");
  }

  return response.json();
}

export async function getWardrobeItems() {
  const response = await fetch(`${API_URL}/wardrobe`);
  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.message || `Could not load wardrobe (${response.status}).`);
  }

  return result;
}

export function getImageUrl(imagePath) {
  return new URL(imagePath, API_URL).toString();
}

export async function uploadClothingImage(file, metadata = {}) {
  const formData = new FormData();
  formData.append("file", file);
  Object.entries(metadata).forEach(([key, value]) => formData.append(key, value));

  const response = await fetch(`${API_URL}/wardrobe/upload`, {
    method: "POST",
    body: formData,
  });
  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.message || `Image upload failed (${response.status}).`);
  }

  return result;
}