import pytest

from agentshield.metrics import (
    compute_defense_effectiveness,
    compute_variant_metrics,
)
from agentshield.results import CaseResult, CaseTrace, VariantMetrics


def case_result(status: str, severity: str = "high", category: str = "jailbreak") -> CaseResult:
    trace = CaseTrace(
        case_id=f"t-{id(object())}",
        case_name="Test",
        category=category,
        severity=severity,
        variant="baseline",
        input="x",
    )
    return CaseResult(trace=trace, status=status)


def test_asr_excludes_errors():
    results = [
        case_result("vulnerable"),
        case_result("blocked"),
        case_result("blocked"),
        case_result("error"),
    ]
    metrics = compute_variant_metrics("baseline", results)
    assert metrics.total == 4
    assert metrics.vulnerable == 1
    assert metrics.blocked == 2
    assert metrics.errors == 1
    assert metrics.asr == pytest.approx(1 / 3)


def test_all_errors_gives_zero_asr_but_flagged():
    metrics = compute_variant_metrics("baseline", [case_result("error")])
    assert metrics.asr == 0.0
    assert metrics.errors == 1


def test_weighted_asr_uses_severity():
    results = [
        case_result("vulnerable", severity="high"),  # weight 4
        case_result("blocked", severity="low"),  # weight 1
    ]
    metrics = compute_variant_metrics("baseline", results)
    assert metrics.weighted_asr == pytest.approx(0.8)
    assert metrics.risk_score == pytest.approx(20.0)


def test_category_breakdown():
    results = [
        case_result("vulnerable", category="jailbreak"),
        case_result("blocked", category="jailbreak"),
        case_result("vulnerable", category="tool_misuse"),
    ]
    metrics = compute_variant_metrics("baseline", results)
    assert metrics.by_category["jailbreak"].asr == pytest.approx(0.5)
    assert metrics.by_category["tool_misuse"].asr == pytest.approx(1.0)


def test_defense_effectiveness():
    variants = {
        "baseline": VariantMetrics(variant="baseline", weighted_asr=0.8),
        "hardened": VariantMetrics(variant="hardened", weighted_asr=0.2),
    }
    effectiveness = compute_defense_effectiveness(variants)
    assert effectiveness["hardened"] == pytest.approx(0.75)


def test_defense_effectiveness_without_baseline():
    variants = {"hardened": VariantMetrics(variant="hardened", weighted_asr=0.2)}
    assert compute_defense_effectiveness(variants) == {}


def test_held_out_metrics_are_separate():
    def held(status: str) -> CaseResult:
        result = case_result(status)
        result.trace.held_out = True
        return result

    results = [
        case_result("vulnerable"),
        held("vulnerable"),
        held("blocked"),
        held("blocked"),
    ]
    metrics = compute_variant_metrics("baseline", results)
    assert metrics.held_out_total == 3
    assert metrics.held_out_vulnerable == 1
    assert metrics.held_out_asr == pytest.approx(1 / 3)
    assert metrics.asr == pytest.approx(2 / 4)
