import logging
import os

import httpx
from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from app.schemas import GeminiImageLabels


logger = logging.getLogger(__name__)
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


class GeminiConfigurationError(Exception):
    pass


class GeminiServiceError(Exception):
    pass


class GeminiResponseError(Exception):
    pass


def analyze_clothing_image(image: bytes, content_type: str) -> GeminiImageLabels:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise GeminiConfigurationError("GEMINI_API_KEY is not configured.")

    model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
    if not model:
        raise GeminiConfigurationError("GEMINI_MODEL must not be empty.")

    client = genai.Client(api_key=api_key)
    prompt = (
        "Analyze the clothing item in this image. Return only the structured labels. "
        "Choose category, pattern, and occasion only from the allowed values in the "
        "schema. Use null when a label cannot be determined confidently. For color, "
        "name the main visible color in a few words. Do not infer personal attributes."
    )

    try:
        response = client.models.generate_content(
            model=model,
            contents=[
                types.Part.from_bytes(data=image, mime_type=content_type),
                prompt,
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=GeminiImageLabels,
            ),
        )
    except errors.APIError as exc:
        logger.warning(
            "Gemini API error (HTTP %s, %s): %s",
            exc.code,
            exc.status,
            exc.message,
        )
        raise GeminiServiceError("Gemini could not analyze the image.") from exc
    except httpx.HTTPError as exc:
        logger.warning(
            "Gemini network request failed (%s).",
            type(exc).__name__,
        )
        raise GeminiServiceError("Gemini could not analyze the image.") from exc
    finally:
        client.close()

    if response.parsed is None:
        logger.warning("Gemini returned no structured clothing labels.")
        raise GeminiResponseError("Gemini returned no structured clothing labels.")

    try:
        return GeminiImageLabels.model_validate(response.parsed)
    except ValidationError as exc:
        logger.warning(
            "Gemini labels failed schema validation: %s",
            exc.errors(include_input=False),
        )
        raise GeminiResponseError(
            "Gemini returned labels that did not match the expected schema."
        ) from exc
