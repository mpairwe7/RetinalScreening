"""Inference service: model lifecycle and prediction pipeline.

Loads the SceneGraphTransformer once at startup. If the checkpoint is missing or
invalid, the service runs in DEMO mode and returns deterministic stub probabilities
so frontend development is not blocked.
"""

from __future__ import annotations

import hashlib
import math
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Final

import numpy as np
import torch
from PIL import Image
from torch.serialization import safe_globals

from app.core.config import Settings
from app.core.logging import get_logger
from app.schemas.disease import Disease
from app.schemas.prediction import (
    ClinicalRecommendation,
    ConfidenceLevel,
    FundusQualityResult,
    ImageMeta,
    Prediction,
    PredictionResponse,
    UncertaintyMetrics,
)
from app.services import disease_catalog
from app.services.image_quality import FundusQuality
from app.services.preprocessing import preprocess

log = get_logger(__name__)

_HIDDEN_DIM: Final[int] = 384
_NUM_REGIONS: Final[int] = 12
_NUM_LAYERS: Final[int] = 2
_NUM_HEADS: Final[int] = 4
_DROPOUT: Final[float] = 0.1
_NUM_ENSEMBLE_BRANCHES: Final[int] = 3


@dataclass(slots=True)
class _Inference:
    probabilities: np.ndarray
    inference_ms: float
    device: str


class InferenceService:
    """Holds the model and exposes a single `predict` coroutine."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._model: torch.nn.Module | None = None
        self._device: torch.device = torch.device("cpu")
        self._demo_mode: bool = False
        self._model_status: str = "uninitialized"

    @property
    def device(self) -> str:
        return str(self._device)

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    @property
    def demo_mode(self) -> bool:
        return self._demo_mode

    @property
    def is_ready(self) -> bool:
        return self.is_loaded and not self._demo_mode

    @property
    def model_status(self) -> str:
        return self._model_status

    async def load(self) -> None:
        """Resolve the device, load the checkpoint, and put the model in eval mode."""
        self._device = self._resolve_device()
        path = self._settings.model_path

        if not path.exists():
            log.warning("model.missing", path=str(path))
            self._model_status = "missing"
            if self._settings.demo_mode_enabled:
                self._demo_mode = True
                self._model_status = "demo"
                return
            raise RuntimeError(f"Model checkpoint not found: {path}")

        try:
            self._load_sync(path)
        except Exception as exc:
            log.error("model.load_failed", error=str(exc), exc_info=True)
            self._model = None
            self._model_status = "failed"
            if self._settings.demo_mode_enabled:
                self._demo_mode = True
                self._model_status = "demo"
                return
            raise RuntimeError("Production model could not be loaded.") from exc

    async def unload(self) -> None:
        self._model = None
        self._model_status = "unloaded"
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def _resolve_device(self) -> torch.device:
        choice = self._settings.model_device
        if choice == "cuda" or (choice == "auto" and torch.cuda.is_available()):
            if torch.cuda.is_available():
                return torch.device("cuda")
            log.warning("device.cuda_requested_unavailable", falling_back="cpu")
        return torch.device("cpu")

    def _load_sync(self, path: Path) -> None:
        from app.ml.vignn import SceneGraphTransformer

        log.info("model.loading", path=str(path), device=self.device)
        self._verify_model_artifact(path)
        checkpoint = self._load_checkpoint(path)

        if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
            model = SceneGraphTransformer(
                num_classes=disease_catalog.NUM_CLASSES,
                num_regions=_NUM_REGIONS,
                hidden_dim=_HIDDEN_DIM,
                num_layers=_NUM_LAYERS,
                num_heads=_NUM_HEADS,
                dropout=_DROPOUT,
                num_ensemble_branches=_NUM_ENSEMBLE_BRANCHES,
            )
            model.load_state_dict(checkpoint["model_state_dict"])
        elif _looks_like_state_dict(checkpoint):
            model = SceneGraphTransformer(
                num_classes=disease_catalog.NUM_CLASSES,
                num_regions=_NUM_REGIONS,
                hidden_dim=_HIDDEN_DIM,
                num_layers=_NUM_LAYERS,
                num_heads=_NUM_HEADS,
                dropout=_DROPOUT,
                num_ensemble_branches=_NUM_ENSEMBLE_BRANCHES,
            )
            model.load_state_dict(checkpoint)
        else:
            raise ValueError(
                "Unsupported checkpoint format. Expected a state_dict or a "
                "{'model_state_dict': ...} payload."
            )

        model.eval().to(self._device)
        self._model = model
        self._demo_mode = False
        self._model_status = "loaded"

    async def predict(
        self,
        *,
        image: Image.Image,
        image_meta: ImageMeta,
        threshold: float,
        top_k: int,
        quality: FundusQuality,
        request_id: str | None = None,
    ) -> PredictionResponse:
        rid = request_id or uuid.uuid4().hex
        result = self._run_inference(image)

        sorted_idx = np.argsort(result.probabilities)[::-1]
        all_predictions = self._build_predictions(result.probabilities, sorted_idx, threshold)
        top_k_predictions = all_predictions[:top_k]
        detected = [p for p in all_predictions if p.above_threshold]
        screening_eligible = quality.is_likely_fundus and not self._demo_mode

        uncertainty = self._uncertainty_metrics(result.probabilities, sorted_idx)
        recommendations = self._recommendations(
            detected,
            top_k_predictions[0],
            screening_eligible=screening_eligible,
        )
        prob_map = {
            disease_catalog.disease_codes()[i]: float(result.probabilities[i])
            for i in range(disease_catalog.NUM_CLASSES)
        }

        log.info(
            "predict.complete",
            request_id=rid,
            inference_ms=result.inference_ms,
            top_code=top_k_predictions[0].code,
            top_prob=top_k_predictions[0].probability,
            detected=len(detected),
            quality=quality.verdict,
            quality_score=quality.score,
            demo=self._demo_mode,
        )

        return PredictionResponse(
            request_id=rid,
            image=image_meta,
            quality=FundusQualityResult(
                score=quality.score,
                verdict=quality.verdict,
                is_likely_fundus=quality.is_likely_fundus,
                warnings=quality.warnings,
                metrics=quality.metrics,
            ),
            screening_eligible=screening_eligible,
            device=result.device,
            demo_mode=self._demo_mode,
            inference_ms=result.inference_ms,
            threshold=threshold,
            top_k=top_k,
            predictions=top_k_predictions,
            detected=detected,
            uncertainty=uncertainty,
            recommendations=recommendations,
            probabilities=prob_map,
        )

    def _run_inference(self, image: Image.Image) -> _Inference:
        start = time.perf_counter()

        if self._model is None:
            probabilities = self._demo_probabilities(image)
        else:
            tensor = preprocess(image, device=self._device)
            with torch.inference_mode():
                output = self._model(tensor)
                if isinstance(output, tuple):
                    output = output[0]
                probabilities = torch.sigmoid(output).cpu().numpy().reshape(-1)

        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return _Inference(
            probabilities=probabilities.astype(np.float32),
            inference_ms=elapsed_ms,
            device=self.device,
        )

    def _demo_probabilities(self, image: Image.Image) -> np.ndarray:
        """Deterministic stubbed probabilities derived from image content.

        Hashing pixel data so the same image yields the same predictions — useful for
        UI development without weights, but plainly NOT a real inference.
        """
        digest = int.from_bytes(hashlib.sha256(image.tobytes()).digest()[:8], "big")
        rng = np.random.default_rng(digest)
        raw = rng.normal(loc=-1.5, scale=1.2, size=disease_catalog.NUM_CLASSES)
        boost = rng.choice(disease_catalog.NUM_CLASSES, size=3, replace=False)
        raw[boost] += rng.uniform(2.0, 3.5, size=3)
        return 1.0 / (1.0 + np.exp(-raw))

    def _build_predictions(
        self,
        probabilities: np.ndarray,
        sorted_idx: np.ndarray,
        threshold: float,
    ) -> list[Prediction]:
        codes = disease_catalog.disease_codes()
        out: list[Prediction] = []
        for rank, idx in enumerate(sorted_idx, start=1):
            disease: Disease = disease_catalog.disease_by_code(codes[idx])
            prob = float(probabilities[idx])
            out.append(
                Prediction(
                    code=disease.code,
                    name=disease.name,
                    probability=prob,
                    rank=rank,
                    confidence_level=_confidence_level(prob),
                    above_threshold=prob >= threshold,
                )
            )
        return out

    @staticmethod
    def _uncertainty_metrics(
        probabilities: np.ndarray, sorted_idx: np.ndarray
    ) -> UncertaintyMetrics:
        eps = 1e-12
        clipped = np.clip(probabilities, eps, 1.0 - eps)
        per_class_entropy = -(clipped * np.log(clipped) + (1 - clipped) * np.log(1 - clipped))
        entropy = float(per_class_entropy.mean())

        variance = float(probabilities.var())
        top1, top2 = float(probabilities[sorted_idx[0]]), float(probabilities[sorted_idx[1]])
        gap = max(top1 - top2, 0.0)

        max_entropy = math.log(2)
        normalized_entropy = entropy / max_entropy
        reliability = float(max(0.0, min(1.0, top1 * (1.0 - normalized_entropy) + 0.5 * gap)))

        return UncertaintyMetrics(
            entropy=entropy,
            variance=variance,
            confidence_gap=gap,
            reliability_score=reliability,
        )

    @staticmethod
    def _recommendations(
        detected: list[Prediction],
        top_pick: Prediction,
        *,
        screening_eligible: bool,
    ) -> list[ClinicalRecommendation]:
        if not screening_eligible:
            return []
        candidates = detected if detected else [top_pick]
        recs: list[ClinicalRecommendation] = []
        for pred in candidates[:3]:
            disease = disease_catalog.disease_by_code(pred.code)
            recs.append(
                ClinicalRecommendation(
                    disease_code=disease.code,
                    disease_name=disease.name,
                    priority=disease.referral_priority,
                    action=_action_for(disease.referral_priority),
                    rationale=(
                        f"{disease.name} detected at {pred.probability:.0%} confidence "
                        f"({pred.confidence_level.replace('_', ' ')})."
                    ),
                )
            )
        return recs

    def _verify_model_artifact(self, path: Path) -> None:
        expected = self._settings.model_sha256
        if not expected:
            return

        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)

        actual = digest.hexdigest()
        if actual.lower() != expected.lower():
            raise ValueError("MODEL_SHA256 does not match the checkpoint on disk.")

    def _load_checkpoint(self, path: Path) -> object:
        try:
            with safe_globals(_trusted_weights_only_globals()):
                return torch.load(path, map_location=self._device, weights_only=True)
        except Exception as exc:
            if not self._settings.allow_unsafe_model_deserialization:
                raise RuntimeError(
                    "Checkpoint could not be loaded via the safe weights-only path. "
                    "Convert it to a state_dict-compatible artifact or explicitly "
                    "enable ALLOW_UNSAFE_MODEL_DESERIALIZATION for trusted legacy files."
                ) from exc

            log.warning("model.unsafe_deserialization_enabled", path=str(path))
            return torch.load(path, map_location=self._device, weights_only=False)


def _confidence_level(probability: float) -> ConfidenceLevel:
    if probability >= 0.85:
        return "very_high"
    if probability >= 0.65:
        return "high"
    if probability >= 0.45:
        return "moderate"
    if probability >= 0.25:
        return "low"
    return "very_low"


def _action_for(priority: str) -> str:
    return {
        "urgent": "Refer to ophthalmology within 24-48 hours.",
        "soon": "Schedule ophthalmology follow-up within 2 weeks.",
        "routine": "Routine ophthalmology review at next visit.",
        "follow_up": "Document and monitor at standard follow-up cadence.",
    }.get(priority, "Clinical correlation recommended.")


def _looks_like_state_dict(checkpoint: object) -> bool:
    return isinstance(checkpoint, dict) and checkpoint and all(
        isinstance(key, str) and torch.is_tensor(value)
        for key, value in checkpoint.items()
    )


def _trusted_weights_only_globals() -> list[tuple[object, str]]:
    return [
        (np._core.multiarray.scalar, "numpy.core.multiarray.scalar"),
        (np.dtype, "numpy.dtype"),
        (np.dtypes.Float64DType, "numpy.dtypes.Float64DType"),
        (np.dtypes.Float32DType, "numpy.dtypes.Float32DType"),
        (np.dtypes.Int64DType, "numpy.dtypes.Int64DType"),
        (np.dtypes.Int32DType, "numpy.dtypes.Int32DType"),
    ]
