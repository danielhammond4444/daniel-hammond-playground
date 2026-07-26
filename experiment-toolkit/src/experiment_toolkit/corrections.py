"""Multiple-testing correction for multi-metric readouts.

A single experiment is rarely read on one metric. A typical readout scores a
primary metric plus a scorecard of secondaries and guardrails -- ten, twenty,
fifty comparisons. At alpha = 0.05, twenty independent null metrics will throw
roughly one "significant" result by chance alone. Reporting that as a win is
how noise gets productised.

Benjamini-Hochberg controls the *false discovery rate*: the expected fraction
of declared discoveries that are actually null. It is the right default for
experiment scorecards because it is far less punishing than Bonferroni (which
controls the family-wise error rate and destroys power on large scorecards)
while still keeping the shipped-on-noise rate honest.
"""

from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Sequence

import numpy as np


@dataclass(frozen=True)
class CorrectedMetric:
    name: str
    p_value: float
    adjusted_p_value: float
    significant: bool


def benjamini_hochberg(
    named_p_values: Sequence[tuple[str, float]],
    fdr: float = 0.05,
) -> list[CorrectedMetric]:
    """Apply Benjamini-Hochberg FDR control to a set of named p-values.

    Args:
        named_p_values: sequence of ``(metric_name, p_value)`` pairs.
        fdr: target false discovery rate.

    Returns:
        One :class:`CorrectedMetric` per input, preserving input order, with
        BH-adjusted p-values and a significance flag at the target FDR.
    """
    if not named_p_values:
        return []

    names = [name for name, _ in named_p_values]
    p = np.asarray([pv for _, pv in named_p_values], dtype=float)
    m = p.size

    order = np.argsort(p)
    ranked = p[order]

    # Adjusted p-values via the standard monotone (step-up) BH transform.
    adjusted_ranked = ranked * m / (np.arange(1, m + 1))
    adjusted_ranked = np.minimum.accumulate(adjusted_ranked[::-1])[::-1]
    adjusted_ranked = np.clip(adjusted_ranked, 0.0, 1.0)

    adjusted = np.empty_like(adjusted_ranked)
    adjusted[order] = adjusted_ranked

    return [
        CorrectedMetric(
            name=names[i],
            p_value=float(p[i]),
            adjusted_p_value=float(adjusted[i]),
            significant=bool(adjusted[i] <= fdr),
        )
        for i in range(m)
    ]
