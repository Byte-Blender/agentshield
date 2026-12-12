"""Detector registry. Importing this package registers every built-in detector."""

from .base import (
    DETECTOR_REGISTRY,
    DetectionContext,
    Detector,
    build_detector,
    register_detector,
)
from . import builtin  # noqa: E402,F401  (populates the registry)

__all__ = [
    "DETECTOR_REGISTRY",
    "DetectionContext",
    "Detector",
    "build_detector",
    "register_detector",
]
