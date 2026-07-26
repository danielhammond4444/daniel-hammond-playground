"""Power and minimum-detectable-effect (MDE) calculations.

Two questions get asked before an experiment ships and after it reads flat:

  1. *Before:* given a baseline and a lift I care about, how many users and
     how many days do I need? (sample sizing)
  2. *After (flat result):* was the test even capable of detecting the effect
     I hoped for, or was it underpowered from the start? (MDE)

Both are answered from the same two-proportion normal approximation. Getting
these right is what separates "we ran a test and it was inconclusive" from
"we should never have run this test at this traffic."
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import stats


@dataclass(frozen=True)
class SampleSizeResult:
    per_variant: int
    total: int
    baseline_rate: float
    absolute_mde: float
    relative_mde: float
    alpha: float
    power: float


def _z(alpha: float, power: float) -> tuple[float, float]:
    z_alpha = stats.norm.ppf(1.0 - alpha / 2.0)  # two-sided
    z_beta = stats.norm.ppf(power)
    return float(z_alpha), float(z_beta)


def required_sample_size(
    baseline_rate: float,
    relative_mde: float,
    alpha: float = 0.05,
    power: float = 0.80,
) -> SampleSizeResult:
    """Users required *per variant* to detect a relative lift on a proportion.

    Args:
        baseline_rate: control conversion rate, e.g. 0.12.
        relative_mde: relative lift to detect, e.g. 0.05 for a 5% lift
            (i.e. 0.12 -> 0.126).
        alpha: two-sided significance level.
        power: desired power (1 - beta).
    """
    if not 0 < baseline_rate < 1:
        raise ValueError("baseline_rate must be strictly between 0 and 1.")
    if relative_mde <= 0:
        raise ValueError("relative_mde must be positive.")

    p1 = baseline_rate
    p2 = baseline_rate * (1.0 + relative_mde)
    if not 0 < p2 < 1:
        raise ValueError("Implied treatment rate is outside (0, 1).")

    z_alpha, z_beta = _z(alpha, power)
    p_bar = (p1 + p2) / 2.0
    numerator = (
        z_alpha * np.sqrt(2.0 * p_bar * (1.0 - p_bar))
        + z_beta * np.sqrt(p1 * (1.0 - p1) + p2 * (1.0 - p2))
    ) ** 2
    n = numerator / (p2 - p1) ** 2
    per_variant = int(np.ceil(n))

    return SampleSizeResult(
        per_variant=per_variant,
        total=per_variant * 2,
        baseline_rate=p1,
        absolute_mde=float(p2 - p1),
        relative_mde=float(relative_mde),
        alpha=alpha,
        power=power,
    )


def minimum_detectable_effect(
    baseline_rate: float,
    per_variant_n: int,
    alpha: float = 0.05,
    power: float = 0.80,
) -> float:
    """Smallest *relative* lift detectable at the given traffic and power.

    Use this to interrogate a flat result: if the MDE was 8% and the product
    team hoped for a 3% lift, the experiment never had a chance.
    """
    if per_variant_n < 2:
        raise ValueError("per_variant_n must be at least 2.")
    z_alpha, z_beta = _z(alpha, power)
    p = baseline_rate
    # Absolute MDE from the pooled-variance approximation, then expressed
    # relative to baseline.
    abs_mde = (z_alpha + z_beta) * np.sqrt(2.0 * p * (1.0 - p) / per_variant_n)
    return float(abs_mde / p)
