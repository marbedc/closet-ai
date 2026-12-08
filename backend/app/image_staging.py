from dataclasses import dataclass
from threading import Lock
from time import monotonic
from uuid import uuid4

from app.schemas import GeminiImageLabels


@dataclass(frozen=True)
class StagedImage:
    filename: str
    content_type: str
    contents: bytes
    suggested_labels: GeminiImageLabels
    expires_at: float


class StagingCapacityError(Exception):
    pass


class StagedImageStore:
    def __init__(self, ttl_seconds: int = 600, max_items: int = 5):
        self.ttl_seconds = ttl_seconds
        self.max_items = max_items
        self._images: dict[str, StagedImage] = {}
        self._lock = Lock()

    def _remove_expired(self) -> None:
        now = monotonic()
        expired_ids = [
            analysis_id
            for analysis_id, image in self._images.items()
            if image.expires_at <= now
        ]
        for analysis_id in expired_ids:
            del self._images[analysis_id]

    def add(
        self,
        filename: str,
        content_type: str,
        contents: bytes,
        suggested_labels: GeminiImageLabels,
    ) -> str:
        with self._lock:
            self._remove_expired()
            if len(self._images) >= self.max_items:
                raise StagingCapacityError

            analysis_id = str(uuid4())
            self._images[analysis_id] = StagedImage(
                filename=filename,
                content_type=content_type,
                contents=contents,
                suggested_labels=suggested_labels,
                expires_at=monotonic() + self.ttl_seconds,
            )
            return analysis_id

    def take(self, analysis_id: str) -> StagedImage | None:
        with self._lock:
            self._remove_expired()
            return self._images.pop(analysis_id, None)

    def discard(self, analysis_id: str) -> bool:
        with self._lock:
            self._remove_expired()
            return self._images.pop(analysis_id, None) is not None
