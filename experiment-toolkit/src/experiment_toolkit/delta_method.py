"""Delta-method variance for ratio metrics.

This is the piece most experiment analyses get subtly, silently wrong.

When the randomisation unit differs from the analysis unit -- users are
randomised, but the metric is *conversion rate per session* or *items per
order* -- the observations inside a unit are correlated, and naive
variance formulas that treat every session as independent understate the
standard error. Confidence intervals come out too narrow and teams ship
changes on noise.

The fix is to keep the *user* as the unit of analysis and treat the metric as
a ratio of two per-user sums, R = sum(n_i) / sum(d_i), then approximate its
variance with the delta method:

    Var(R) = (1 / (N * d_bar**2)) * [ Var(n) - 2*R*Cov(n, d) + R**2 * Var(d) ]

where ``n_i`` and ``d_i`` are the numerator and denominator contributed by
user ``i``, ``N`` is the number of users, and ``d_bar`` is the mean
denominator. This correctly propagates the within-user correlation.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike
from scipy import stats


@dataclass(frozen=True)
class RatioEstimate:
    """A ratio-metric point estimate with delta-method variance."""

    ratio: float
    variance: float
    n_units: int

    @property
    def std_error(self) -> float:
        return float(np.sqrt(self.variance))


@dataclass(frozen=True)
class RatioComparison:
    """Two-sample comparison of ratio metrics between variants."""

    absolute_effect: float
    relative_effect: float
    std_error: float
    z_score: float
    p_value: float
    ci_low: float
    ci_high: float
    control: RatioEstimate
    treatment: RatioEstimate


def ratio_estimate(numerator: ArrayLike, denominator: ArrayLike) -> RatioEstimate:
    """Estimate a per-unit ratio metric and its delta-method variance."""
    n = np.asarray(numerator, dtype=float)
    d = np.asarray(denominator, dtype=float)
    if n.shape != d.shape:
        raise ValueError("numerator and denominator must have the same shape.")
    if n.size < 2:
        raise ValueError("Need at least two units for a variance estimate.")

    n_units = n.size
    d_bar = d.mean()
    if d_bar == 0:
        raise ValueError("Mean denominator is zero; ratio is undefined.")

    ratio = n.sum() / d.sum()

    var_n = np.var(n, ddof=1)
    var_d = np.var(d, ddof=1)
    cov_nd = np.cov(n, d, ddof=1)[0, 1]

    variance = (
        var_n - 2.0 * ratio * cov_nd + ratio**2 * var_d
    ) / (n_units * d_bar**2)

    return RatioEstimate(ratio=float(ratio), variance=float(variance), n_units=int(n_units))


def compare_ratios(
    control_num: ArrayLike,
    control_den: ArrayLike,
    treatment_num: ArrayLike,
    treatment_den: ArrayLike,
    confidence: float = 0.95,
) -> RatioComparison:
    """Compare a ratio metric across two independent variants.

    Returns absolute and relative lift, a z-test p-value, and a confidence
    interval, all built on delta-method variances so the interval width
    reflects the true unit-of-analysis correlation.
    """
    ctrl = ratio_estimate(control_num, control_den)
    treat = ratio_estimate(treatment_num, treatment_den)

    absolute = treat.ratio - ctrl.ratio
    se = float(np.sqrt(ctrl.variance + treat.variance))
    if se == 0:
        raise ValueError("Combined standard error is zero; cannot form a test.")

    z = absolute / se
    p = float(2.0 * stats.norm.sf(abs(z)))
    z_crit = float(stats.norm.ppf(0.5 + confidence / 2.0))

    relative = absolute / ctrl.ratio if ctrl.ratio != 0 else float("nan")

    return RatioComparison(
        absolute_effect=float(absolute),
        relative_effect=float(relative),
        std_error=se,
        z_score=float(z),
        p_value=p,
        ci_low=float(absolute - z_crit * se),
        ci_high=float(absolute + z_crit * se),
        control=ctrl,
        treatment=treat,
    )
