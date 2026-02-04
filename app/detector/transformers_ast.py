from __future__ import annotations

from dataclasses import dataclass
from threading import Lock

import numpy as np
from transformers import pipeline

from app.config import settings


@dataclass(frozen=True)
class DetectionResult:
    bonafide_score: float
    spoof_score: float


class ASTSpoofDetector:
    def __init__(self, model_id: str):
        self.model_id = model_id
        # top_k=None returns all labels
        self._pipe = pipeline(
            task="audio-classification",
            model=model_id,
            top_k=None,
        )

    def predict(self, audio: np.ndarray, sample_rate: int) -> DetectionResult:
        outputs = self._pipe(
            {"array": audio, "sampling_rate": sample_rate},
        )
        # outputs: list[dict(label=..., score=...)]
        bonafide = None
        spoof = None
        for item in outputs:
            label = str(item.get("label", "")).strip().lower()
            score = float(item.get("score", 0.0))
            if label == "bonafide":
                bonafide = score
            elif label == "spoof":
                spoof = score

        if bonafide is None or spoof is None:
            # Some pipelines only return top-1. Fall back to best-effort mapping.
            best = max(outputs, key=lambda x: float(x.get("score", 0.0))) if outputs else {}
            label = str(best.get("label", "")).strip().lower()
            score = float(best.get("score", 0.0))
            if label == "bonafide":
                bonafide, spoof = score, 1.0 - score
            elif label == "spoof":
                spoof, bonafide = score, 1.0 - score
            else:
                raise RuntimeError(f"Unexpected model labels: {outputs}")

        return DetectionResult(bonafide_score=float(bonafide), spoof_score=float(spoof))


_singleton: ASTSpoofDetector | None = None
_lock = Lock()


def get_detector() -> ASTSpoofDetector:
    global _singleton
    if _singleton is not None:
        return _singleton
    with _lock:
        if _singleton is None:
            _singleton = ASTSpoofDetector(model_id=settings.model_id)
        return _singleton

