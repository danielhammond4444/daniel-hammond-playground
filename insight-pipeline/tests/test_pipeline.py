"""Tests for insight-pipeline.

The headline tests prove the guard does its job: a faithful narrative passes,
and a narrative containing a fabricated number is caught. This is the property
the whole design exists to guarantee.
"""

from __future__ import annotations

import numpy as np
import pytest

from insight_pipeline import (
    Figure,
    InsightPayload,
    OpportunitySizing,
    size_opportunity,
    verify_narrative,
    extract_numbers,
    run,
)


def make_payload() -> InsightPayload:
    sizing = size_opportunity(
        affected_traffic=2_000_000,
        baseline_rate=0.18,
        relative_uplift=0.05,
        conversion_values=np.full(500, 55.0) + np.random.default_rng(0).normal(0, 5, 500),
    )
    return InsightPayload(
        headline_metric="listing-page filter",
        sizing=sizing,
        figures=[Figure("annual_revenue_uplift", 312_000, "currency", "Annual uplift")],
    )


def test_extract_handles_currency_percent_and_suffixes():
    nums = extract_numbers("We saw $1.2M from a 5.4% lift on 1,234,567 sessions.")
    values = [n.value for n in nums]

    def has(target: float) -> bool:
        return any(abs(v - target) < 1e-6 for v in values)

    assert has(0.054)      # 5.4%
    assert has(1_200_000)  # $1.2M
    assert has(1_234_567)  # grouped integer


def test_guard_passes_faithful_narrative():
    payload = make_payload()
    allowed = payload.allowed_values()
    s = payload.sizing
    text = (
        f"The opportunity is about ${s.point_estimate:,.0f}, with a filter change "
        f"driving a 5.0% uplift."
    )
    result = verify_narrative(text, allowed)
    assert result.ok, result.reason


def test_guard_catches_hallucinated_number():
    payload = make_payload()
    allowed = payload.allowed_values()
    # $9.9M appears nowhere in the payload.
    text = "The change is worth $9.9M annually, a slam dunk."
    result = verify_narrative(text, allowed)
    assert not result.ok
    assert any("9.9" in n.raw for n in result.unmatched)


def test_guard_ignores_incidental_small_integers():
    payload = make_payload()
    allowed = payload.allowed_values()
    text = "Across 4 regions and 3 teams, the opportunity holds."
    result = verify_narrative(text, allowed)
    assert result.ok


def test_pipeline_ships_faithful_template_narrative():
    payload = make_payload()
    result = run(payload)
    assert result.shipped
    assert result.guard.ok
    assert result.attempts == 1


def test_sizing_ci_brackets_point_estimate():
    s = size_opportunity(
        affected_traffic=1_000_000,
        baseline_rate=0.1,
        relative_uplift=0.05,
        conversion_values=np.full(200, 40.0) + np.random.default_rng(1).normal(0, 8, 200),
    )
    assert s.ci_low <= s.point_estimate <= s.ci_high


def test_pipeline_refuses_persistent_hallucination():
    """A client that always fabricates a number must never be shipped."""
    payload = make_payload()

    class LyingClient:
        def complete(self, system: str, user: str) -> str:  # noqa: ARG002
            return "This is worth $42.0M, guaranteed."

    result = run(payload, client=LyingClient(), max_attempts=3)
    assert not result.shipped
    assert result.attempts == 3
    assert not result.guard.ok


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
