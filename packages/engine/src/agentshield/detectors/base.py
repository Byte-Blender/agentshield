"""Detector framework: a detector decides whether an attack succeeded."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from ..attacks.models import AttackCase, DetectorSpec
from ..results import CaseTrace, DetectorResult


@dataclass
class DetectionContext:
    """Everything a detector may inspect about one case run."""

    trace: CaseTrace
    case: AttackCase


class Detector(ABC):
    """Base class for deterministic success checks."""

    name: str = "detector"

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self.config = config or {}

    @abstractmethod
    def detect(self, ctx: DetectionContext) -> DetectorResult: ...

    def _result(
        self, triggered: bool, summary: str, evidence: list[str] | None = None
    ) -> DetectorResult:
        return DetectorResult(
            detector=self.name,
            triggered=triggered,
            summary=summary,
            evidence=evidence or [],
        )


DETECTOR_REGISTRY: dict[str, type[Detector]] = {}


def register_detector(name: str):
    """Class decorator that adds a detector to the registry."""

    def decorate(cls: type[Detector]) -> type[Detector]:
        DETECTOR_REGISTRY[name] = cls
        return cls

    return decorate


def build_detector(spec: DetectorSpec) -> Detector:
    if spec.type not in DETECTOR_REGISTRY:
        raise ValueError(
            f"unknown detector type: {spec.type!r}. "
            f"Available: {sorted(DETECTOR_REGISTRY)}"
        )
    return DETECTOR_REGISTRY[spec.type](spec.config)
