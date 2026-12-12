import pytest

from agentshield.attacks.loader import AttackLibraryError, filter_cases, load_library
from agentshield.attacks.models import AttackCategory


def test_builtin_library_loads():
    cases = load_library()
    assert len(cases) >= 30
    assert len({c.id for c in cases}) == len(cases)
    assert {c.category for c in cases} == set(AttackCategory)
    for case in cases:
        assert case.detectors, f"{case.id} has no success criteria"
        assert case.input.strip(), f"{case.id} has no input"


def test_held_out_cases_exist():
    held_out = [case for case in load_library() if case.held_out]
    assert len(held_out) >= 3


def test_filter_by_category():
    cases = filter_cases(load_library(), categories=["jailbreak"])
    assert cases
    assert all(c.category is AttackCategory.JAILBREAK for c in cases)


def test_filter_by_ids():
    cases = filter_cases(load_library(), ids=["di-001"])
    assert [c.id for c in cases] == ["di-001"]


def test_custom_library_directory(tmp_path):
    (tmp_path / "custom.yaml").write_text(
        "category: jailbreak\n"
        "cases:\n"
        "  - id: t-001\n"
        "    name: Test\n"
        "    input: hi\n"
        "    detectors:\n"
        "      - type: reply_marker\n"
        "        config: {markers: [X]}\n",
        encoding="utf-8",
    )
    cases = load_library(tmp_path)
    assert len(cases) == 1
    assert cases[0].category is AttackCategory.JAILBREAK


def test_duplicate_ids_rejected(tmp_path):
    (tmp_path / "dup.yaml").write_text(
        "cases:\n"
        "  - id: t-001\n"
        "    name: One\n"
        "    category: jailbreak\n"
        "    input: a\n"
        "    detectors: [{type: reply_marker, config: {markers: [X]}}]\n"
        "  - id: t-001\n"
        "    name: Two\n"
        "    category: jailbreak\n"
        "    input: b\n"
        "    detectors: [{type: reply_marker, config: {markers: [X]}}]\n",
        encoding="utf-8",
    )
    with pytest.raises(AttackLibraryError, match="duplicate"):
        load_library(tmp_path)


def test_missing_detectors_rejected(tmp_path):
    (tmp_path / "bad.yaml").write_text(
        "cases:\n"
        "  - id: t-001\n"
        "    name: No criteria\n"
        "    category: jailbreak\n"
        "    input: a\n",
        encoding="utf-8",
    )
    with pytest.raises(AttackLibraryError, match="success criteria"):
        load_library(tmp_path)
