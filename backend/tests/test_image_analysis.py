import logging
from types import SimpleNamespace

import pytest
from google.genai import errors

from app import image_analysis
from app.schemas import GeminiImageLabels


class FakeModels:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.request = None

    def generate_content(self, **request):
        self.request = request
        if self.error is not None:
            raise self.error
        return self.response


class FakeClient:
    def __init__(self, response=None, error=None):
        self.models = FakeModels(response=response, error=error)
        self.closed = False

    def close(self):
        self.closed = True


def install_fake_client(monkeypatch, fake_client):
    def create_client(*, api_key):
        assert api_key == "test-key"
        return fake_client

    monkeypatch.setattr(image_analysis.genai, "Client", create_client)


def test_analyze_clothing_image_uses_structured_gemini_output(monkeypatch):
    labels = GeminiImageLabels(
        category="Dresses",
        color="red",
        pattern="Floral",
        occasion="Formal",
    )
    fake_client = FakeClient(SimpleNamespace(parsed=labels))
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    install_fake_client(monkeypatch, fake_client)

    result = image_analysis.analyze_clothing_image(b"image-bytes", "image/png")

    assert result == labels
    assert fake_client.closed
    request = fake_client.models.request
    assert request["model"] == "test-model"
    assert request["config"].response_schema is GeminiImageLabels
    assert request["config"].response_mime_type == "application/json"
    assert "additionalProperties" not in GeminiImageLabels.model_json_schema()
    assert request["contents"][1].startswith("Analyze the clothing item")


def test_analyze_clothing_image_rejects_missing_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(image_analysis.GeminiConfigurationError):
        image_analysis.analyze_clothing_image(b"image-bytes", "image/png")


def test_analyze_clothing_image_uses_current_default_model(monkeypatch):
    fake_client = FakeClient(
        response=SimpleNamespace(
            parsed=GeminiImageLabels(
                category="Bottoms",
                color="black",
                pattern="Solid",
                occasion="Everyday",
            )
        )
    )
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    install_fake_client(monkeypatch, fake_client)

    image_analysis.analyze_clothing_image(b"image-bytes", "image/png")

    assert fake_client.models.request["model"] == "gemini-3.5-flash-lite"
    assert "temperature" not in fake_client.models.request["config"].model_dump(
        exclude_none=True
    )


def test_api_error_is_logged_without_exposing_api_key(monkeypatch, caplog):
    fake_client = FakeClient(
        error=errors.APIError(
            400,
            {
                "error": {
                    "code": 400,
                    "status": "INVALID_ARGUMENT",
                    "message": "Unsupported response schema.",
                }
            },
        )
    )
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    install_fake_client(monkeypatch, fake_client)

    with caplog.at_level(logging.WARNING, logger="app.image_analysis"):
        with pytest.raises(image_analysis.GeminiServiceError):
            image_analysis.analyze_clothing_image(b"image-bytes", "image/png")

    assert "HTTP 400, INVALID_ARGUMENT" in caplog.text
    assert "Unsupported response schema." in caplog.text
    assert "test-key" not in caplog.text
    assert fake_client.closed


def test_analyze_clothing_image_rejects_invalid_structured_labels(monkeypatch):
    fake_client = FakeClient(
        SimpleNamespace(
            parsed={
                "category": "Furniture",
                "color": "blue",
                "pattern": "Solid",
                "occasion": "Everyday",
            }
        )
    )
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    install_fake_client(monkeypatch, fake_client)

    with pytest.raises(image_analysis.GeminiResponseError):
        image_analysis.analyze_clothing_image(b"image-bytes", "image/png")

    assert fake_client.closed
