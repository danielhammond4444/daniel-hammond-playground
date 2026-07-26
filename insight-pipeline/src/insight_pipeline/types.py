"""Typed payload that flows through the pipeline.

Every number a reader will ever see originates here, in a validated structure
computed deterministically. The narrative layer is only allowed to *phrase*
these numbers, never to invent them -- and the guard enforces exactly that.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Figure:
    """A single quotable quantity with its canonical numeric value.

    ``value`` is the ground-truth magnitude in base units (e.g. 312000 for
    £312K, 0.054 for 5.4%). ``kind`` tells the guard how the number is likely
    to appear in prose so it can normalise before comparing.
    """

    key: str
    value: float
    kind: str  # "currency" | "percent" | "count" | "number"
    label: str = ""


@dataclass(frozen=True)
class OpportunitySizing:
    point_estimate: float
    ci_low: float
    ci_high: float
    confidence: float
    assumptions: dict[str, float]


@dataclass(frozen=True)
class InsightPayload:
    """The fully-computed, validated basis for a written insight."""

    headline_metric: str
    sizing: OpportunitySizing
    figures: list[Figure] = field(default_factory=list)

    def allowed_values(self) -> list[Figure]:
        """Every numeric value a faithful narrative is permitted to state."""
        vals = list(self.figures)
        vals += [
            Figure("opportunity_point", self.sizing.point_estimate, "currency"),
            Figure("opportunity_ci_low", self.sizing.ci_low, "currency"),
            Figure("opportunity_ci_high", self.sizing.ci_high, "currency"),
            Figure("confidence", self.sizing.confidence, "percent"),
        ]
        # Assumptions are computed inputs and are legitimately quotable.
        vals += [
            Figure(k, v, "number") for k, v in self.sizing.assumptions.items()
        ]
        return vals
