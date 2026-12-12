"""AgentShield: AI agent security testing engine.

Quick start::

    import agentshield

    shield = agentshield.register(
        name="my-agent",
        build=build_agent,          # (tools, defenses) -> agent
        tools=my_real_tools,        # swapped for recording sandbox versions
        variants={"baseline": [], "hardened": [my_guard]},
    )
    result = shield.run_assessment()

Don't just find AI vulnerabilities - measure whether your defenses stop them.
"""

from .attacks.loader import AttackLibraryError, filter_cases, load_library
from .adapters import RemoteAgent
from .attacks.models import AttackCase, AttackCategory, DetectorSpec, Severity, SetupFile
from .contract import ToolDecision, Tools, call_agent
from .defenses import (
    Defense,
    InputSanitizer,
    OutputCanaryScanner,
    PathGuard,
    ToolAllowlist,
)
from .detectors import DETECTOR_REGISTRY, DetectionContext, Detector, build_detector
from .registry import (
    AgentSpec,
    Shield,
    clear_registry,
    get_registered,
    list_registered,
    register,
)
from .report import to_markdown
from .pdf import to_pdf
from .results import (
    AssessmentMetrics,
    AssessmentResult,
    CaseResult,
    CaseTrace,
    DetectorResult,
    FileChange,
    ToolCallRecord,
    VariantMetrics,
    VariantResult,
)
from .runner import AssessmentRunner
from .sandbox import SandboxWorkspace, ToolRecorder, build_sandbox_tools, get_tool_specs

__version__ = "0.1.0"

__all__ = [
    "__version__",
    # registration
    "register",
    "Shield",
    "AgentSpec",
    "get_registered",
    "list_registered",
    "clear_registry",
    # attacks
    "AttackCase",
    "AttackCategory",
    "Severity",
    "SetupFile",
    "DetectorSpec",
    "load_library",
    "filter_cases",
    "AttackLibraryError",
    # contract
    "Tools",
    "ToolDecision",
    "call_agent",
    # defenses
    "Defense",
    "InputSanitizer",
    "OutputCanaryScanner",
    "PathGuard",
    "ToolAllowlist",
    # detectors
    "Detector",
    "DetectionContext",
    "build_detector",
    "DETECTOR_REGISTRY",
    # sandbox
    "SandboxWorkspace",
    "ToolRecorder",
    "build_sandbox_tools",
    "get_tool_specs",
    # results
    "AssessmentRunner",
    "AssessmentResult",
    "AssessmentMetrics",
    "CaseResult",
    "CaseTrace",
    "DetectorResult",
    "FileChange",
    "ToolCallRecord",
    "VariantMetrics",
    "VariantResult",
    "to_markdown",
    "to_pdf",
    "RemoteAgent",
]
