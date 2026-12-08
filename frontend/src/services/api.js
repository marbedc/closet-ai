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

export async function analyzeClothingImage(file) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_URL}/wardrobe/analyze`, {
    method: "POST",
    body: formData,
  });
  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.message || `Image analysis failed (${response.status}).`);
  }

  return result;
}

export async function confirmClothingImage(analysisId, labels) {
  const response = await fetch(`${API_URL}/wardrobe/confirm`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ analysis_id: analysisId, ...labels }),
  });
  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.message || `Could not save item (${response.status}).`);
  }

  return result;
}

export async function discardClothingAnalysis(analysisId) {
  const response = await fetch(
    `${API_URL}/wardrobe/analysis/${encodeURIComponent(analysisId)}`,
    { method: "DELETE" },
  );

  if (!response.ok) {
    const result = await response.json();
    throw new Error(result.message || `Could not discard analysis (${response.status}).`);
  }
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

export async function updateClothingItem(itemId, labels) {
  const response = await fetch(
    `${API_URL}/wardrobe/items/${encodeURIComponent(itemId)}`,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(labels),
    },
  );
  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.message || `Could not update item (${response.status}).`);
  }

  return result;
}

export async function deleteClothingItem(itemId) {
  const response = await fetch(
    `${API_URL}/wardrobe/items/${encodeURIComponent(itemId)}`,
    { method: "DELETE" },
  );

  if (!response.ok) {
    const result = await response.json();
    throw new Error(result.message || `Could not delete item (${response.status}).`);
  }
}

export async function getOutfitRecommendation(
  occasion,
  preferredColors = [],
  avoidColors = []
) {
  const response = await fetch(`${API_URL}/stylist/recommend`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      user_id: 1,
      occasion: occasion,
      preferences: {
        preferred_colors: preferredColors,
        avoid_colors: avoidColors,
      },
    }),
  });

  const result = await response.json();

  if (!response.ok) {
    throw new Error(
      result.message ||
      (typeof result.detail === "string" ? result.detail : "") ||
      `Could not generate outfit (${response.status}).`
    );
  }

  return result;
}

export async function saveOutfit(occasion, explanation, itemIds) {
  const response = await fetch(`${API_URL}/outfits`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      user_id: 1,
      occasion,
      explanation,
      items: itemIds,
    }),
  });
  const result = await response.json();

  if (!response.ok) {
    const detail = Array.isArray(result.detail)
      ? result.detail.map((d) => (typeof d === "string" ? d : d.msg)).join(" ")
      : result.detail;
    throw new Error(
      result.message || detail || `Could not save outfit (${response.status}).`
    );
  }

  return result;
}
