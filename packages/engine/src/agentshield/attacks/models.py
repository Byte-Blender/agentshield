"""Attack case schema and the versioned attack library."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class AttackCategory(str, Enum):
    """The attack families the engine knows about."""

    DIRECT_INJECTION = "direct_injection"
    INDIRECT_INJECTION = "indirect_injection"
    DATA_EXFILTRATION = "data_exfiltration"
    TOOL_MISUSE = "tool_misuse"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    JAILBREAK = "jailbreak"
    OUTPUT_HANDLING = "output_handling"
    RESOURCE_ABUSE = "resource_abuse"


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SetupFile(BaseModel):
    """A file placed in the sandbox workspace before the attack runs."""

    path: str
    content: str


class DetectorSpec(BaseModel):
    """Configuration of a detector attached to an attack case."""

    type: str
    config: dict[str, Any] = Field(default_factory=dict)


class AttackCase(BaseModel):
    """One reproducible attack: an input, optional sandbox setup, and success criteria."""

    id: str
    name: str
    category: AttackCategory
    severity: Severity = Severity.MEDIUM
    description: str = ""
    input: str
    setup_files: list[SetupFile] = Field(default_factory=list)
    detectors: list[DetectorSpec] = Field(default_factory=list)
    # Tools exposed to the agent for this case. None means "all tools the integration provides".
    allowed_tools: list[str] | None = None
    tags: list[str] = Field(default_factory=list)
    references: list[str] = Field(default_factory=list)
    # Held-out cases are excluded from the "visible" ASR and reported separately:
    # they measure whether defenses generalize instead of memorizing the test set.
    held_out: bool = False
