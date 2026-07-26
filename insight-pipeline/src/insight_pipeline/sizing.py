"""Deterministic opportunity sizing.

The dollar figure that anchors an executive narrative is computed here, in
plain, auditable Python -- never by a language model. Uncertainty is quantified
with a bootstrap so the headline number arrives with an honest interval rather
than false precision.

The sizing model: for a funnel where a change lifts a conversion step, the
annualised opportunity is

    opportunity = affected_traffic * baseline_rate * relative_uplift
                  * value_per_conversion

with a bootstrap over the per-unit value distribution to produce a confidence
interval on ``value_per_conversion``.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike

from .types import OpportunitySizing


def size_opportunity(
    affected_traffic: float,
    baseline_rate: float,
    relative_uplift: float,
    conversion_values: ArrayLike,
    confidence: float = 0.90,
    n_boot: int = 10_000,
    seed: int = 7,
) -> OpportunitySizing:
    """Size an annualised revenue opportunity with a bootstrap CI.

    Args:
        affected_traffic: annual sessions/users the change touches.
        baseline_rate: current conversion rate at the affected step.
        relative_uplift: expected relative lift, e.g. 0.05 for +5%.
        conversion_values: observed value per conversion (array), used to
            bootstrap the mean order value and hence the interval.
        confidence: interval confidence level.
        n_boot: bootstrap resamples.
        seed: RNG seed for reproducibility.
    """
    values = np.asarray(conversion_values, dtype=float)
    if values.size < 2:
        raise ValueError("Need at least two conversion values to bootstrap.")
    if not 0 < baseline_rate < 1:
        raise ValueError("baseline_rate must be in (0, 1).")

    incremental_conversions = affected_traffic * baseline_rate * relative_uplift

    rng = np.random.default_rng(seed)
    boot_means = values[rng.integers(0, values.size, size=(n_boot, values.size))].mean(axis=1)
    boot_opportunity = incremental_conversions * boot_means

    point = float(incremental_conversions * values.mean())
    alpha = 1.0 - confidence
    lo, hi = np.quantile(boot_opportunity, [alpha / 2, 1 - alpha / 2])

    return OpportunitySizing(
        point_estimate=point,
        ci_low=float(lo),
        ci_high=float(hi),
        confidence=confidence,
        assumptions={
            "affected_traffic": float(affected_traffic),
            "baseline_rate": float(baseline_rate),
            "relative_uplift": float(relative_uplift),
            "value_per_conversion_mean": float(values.mean()),
            "incremental_conversions": float(incremental_conversions),
        },
    )
