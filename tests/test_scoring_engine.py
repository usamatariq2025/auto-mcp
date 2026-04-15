"""Tests for the scoring engine."""
import pytest
from shared.message_types import ValidationIssue
from agents.validator.scoring_engine import (
    calculate_score,
    MIN_SCORE,
    MAX_WARNING_DEDUCTION,
)


def _issue(severity="critical", code="TEST", category="syntax", points=None):
    return ValidationIssue(
        severity=severity,
        message=f"test {severity}",
        code=code,
        category=category,
        points_deducted=points,
    )


class TestPerfectScore:
    def test_no_issues_returns_100(self):
        score, breakdown = calculate_score([], [], [])
        assert score == 100
        assert breakdown["points_deducted"] == 0

    def test_empty_lists_breakdown_fields(self):
        score, bd = calculate_score([], [], [])
        assert bd["critical_issues"] == 0
        assert bd["warnings"] == 0
        assert bd["suggestions"] == 0
        assert bd["has_critical_errors"] is False


class TestCriticalDeductions:
    def test_single_critical_deducts(self):
        score, _ = calculate_score([_issue()], [], [])
        assert score < 100

    def test_syntax_error_deduction(self):
        score, bd = calculate_score(
            [_issue(code="SYNTAX_ERROR", category="syntax")], [], []
        )
        assert bd["critical_deduction"] == 15
        assert score == 100 - 15

    def test_category_cap_prevents_over_deduction(self):
        """Multiple syntax errors should be capped at 40 points."""
        issues = [_issue(code="SYNTAX_ERROR", category="syntax") for _ in range(5)]
        score, bd = calculate_score(issues, [], [])
        assert bd["critical_deduction"] <= 40

    def test_missing_fastmcp_deduction(self):
        score, _ = calculate_score(
            [_issue(code="MISSING_FASTMCP", category="import")], [], []
        )
        assert score == 100 - 50


class TestWarningDeductions:
    def test_single_warning(self):
        score, bd = calculate_score(
            [], [_issue(severity="warning", code="MISSING_TIMEOUT")], []
        )
        assert bd["warning_deduction"] == 5
        assert score == 95

    def test_warning_cap(self):
        """Warnings should be capped at MAX_WARNING_DEDUCTION."""
        warnings = [
            _issue(severity="warning", code=f"W{i}") for i in range(10)
        ]
        score, bd = calculate_score([], warnings, [])
        assert bd["warning_deduction"] <= MAX_WARNING_DEDUCTION

    def test_each_warning_max_5_points(self):
        score, bd = calculate_score(
            [], [_issue(severity="warning", code="X", points=20)], []
        )
        # Individual warning capped at 5
        assert bd["warning_deduction"] <= 5


class TestSuggestions:
    def test_suggestions_never_deduct(self):
        suggestions = [_issue(severity="suggestion", points=10) for _ in range(5)]
        score, bd = calculate_score([], [], suggestions)
        assert bd["suggestion_deduction"] == 0
        assert score == 100


class TestImprovementSignals:
    def test_critical_count_decreased_gives_bonus(self):
        signals = {
            "critical_count_decreased": True,
            "previous_critical_count": 4,
            "current_critical_count": 1,
            "syntax_error_resolved": False,
            "only_warnings_suggestions": False,
        }
        score_with, _ = calculate_score(
            [_issue(code="RUNTIME_ERROR", category="runtime")], [], [],
            improvement_signals=signals,
        )
        score_without, _ = calculate_score(
            [_issue(code="RUNTIME_ERROR", category="runtime")], [], [],
        )
        assert score_with > score_without

    def test_syntax_resolved_gives_bonus(self):
        signals = {
            "critical_count_decreased": False,
            "previous_critical_count": 1,
            "current_critical_count": 1,
            "syntax_error_resolved": True,
            "only_warnings_suggestions": False,
        }
        score, _ = calculate_score(
            [_issue(code="RUNTIME_ERROR", category="runtime")], [], [],
            improvement_signals=signals,
        )
        # Should get a 20-point bonus for resolving syntax
        base, _ = calculate_score(
            [_issue(code="RUNTIME_ERROR", category="runtime")], [], [],
        )
        assert score > base

    def test_only_warnings_enforces_minimum_70(self):
        signals = {
            "critical_count_decreased": False,
            "previous_critical_count": 0,
            "current_critical_count": 0,
            "syntax_error_resolved": False,
            "only_warnings_suggestions": True,
        }
        # Even with heavy warnings, should be at least 70
        warnings = [_issue(severity="warning", code=f"W{i}") for i in range(10)]
        score, _ = calculate_score([], warnings, [], improvement_signals=signals)
        assert score >= 70


class TestMinScore:
    def test_fatal_error_uses_min_score(self):
        score, _ = calculate_score(
            [_issue(code="UNPARSEABLE_CODE", category="syntax")], [], []
        )
        assert score >= MIN_SCORE

    def test_score_never_negative(self):
        # Pile on every category
        issues = [
            _issue(code="SYNTAX_ERROR", category="syntax"),
            _issue(code="MISSING_FASTMCP", category="import"),
            _issue(code="REGRESSION_FASTMCP_REMOVED", category="regression"),
            _issue(code="RUNTIME_ERROR", category="runtime"),
            _issue(code="DANGEROUS_EVAL", category="execution"),
        ]
        score, _ = calculate_score(issues, [], [])
        assert score >= 0


class TestScoreClamp:
    def test_score_max_100(self):
        signals = {
            "critical_count_decreased": True,
            "previous_critical_count": 10,
            "current_critical_count": 0,
            "syntax_error_resolved": True,
            "only_warnings_suggestions": True,
        }
        score, _ = calculate_score([], [], [], improvement_signals=signals)
        assert score <= 100
