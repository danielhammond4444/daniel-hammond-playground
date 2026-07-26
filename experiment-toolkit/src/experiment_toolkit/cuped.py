"""CUPED variance reduction.

CUPED (Controlled-experiment Using Pre-Experiment Data) exploits the fact that
a user's behaviour *before* the experiment is highly correlated with their
behaviour *during* it. By regressing out that pre-period covariate we remove
variance that has nothing to do with the treatment, tightening confidence
intervals without touching the point estimate's unbiasedness.

The adjusted metric is:

    y_cuped = y - theta * (x - mean(x))

where ``x`` is the pre-period covariate and ``theta = cov(x, y) / var(x)``.
``theta`` is estimated on the *pooled* data (both variants) so it cannot leak
treatment signal into the adjustment. The expected variance reduction is
``rho**2`` where ``rho`` is the pre/post correlation -- a covariate correlated
at 0.7 buys roughly a 50% variance cut, which is often equivalent to doubling
the sample size for free.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike


@dataclass(frozen=True)
class CUPEDResult:
    """Outcome of a CUPED adjustment."""

    adjusted: np.ndarray
    theta: float
    correlation: float
    variance_reduction: float  # fraction, in [0, 1]

    @property
    def effective_sample_multiplier(self) -> float:
        """How much larger an unadjusted sample would need to be to match."""
        if self.variance_reduction >= 1.0:
            return float("inf")
        return 1.0 / (1.0 - self.variance_reduction)


def apply_cuped(
    metric: ArrayLike,
    covariate: ArrayLike,
    theta: float | None = None,
) -> CUPEDResult:
    """Return the CUPED-adjusted metric and diagnostics.

    Args:
        metric: in-experiment metric per unit (``y``).
        covariate: pre-experiment covariate per unit (``x``), typically the
            same metric measured over an equal-length pre-period.
        theta: optional pre-computed pooled theta. If ``None`` it is estimated
            from the supplied arrays. In a real analysis, estimate theta once
            on the pooled data and pass it into each variant to avoid leakage.

    Returns:
        A :class:`CUPEDResult` whose ``.adjusted`` array has the same mean as
        ``metric`` but (usually) lower variance.
    """
    y = np.asarray(metric, dtype=float)
    x = np.asarray(covariate, dtype=float)
    if y.shape != x.shape:
        raise ValueError("metric and covariate must have the same shape.")
    if y.size < 2:
        raise ValueError("Need at least two observations for CUPED.")

    var_x = np.var(x, ddof=1)
    if var_x == 0:
        # A constant covariate carries no information; adjustment is a no-op.
        return CUPEDResult(
            adjusted=y.copy(), theta=0.0, correlation=0.0, variance_reduction=0.0
        )

    if theta is None:
        theta = float(np.cov(x, y, ddof=1)[0, 1] / var_x)

    adjusted = y - theta * (x - x.mean())

    rho = float(np.corrcoef(x, y)[0, 1])
    var_reduction = 1.0 - (np.var(adjusted, ddof=1) / np.var(y, ddof=1))

    return CUPEDResult(
        adjusted=adjusted,
        theta=float(theta),
        correlation=rho,
        variance_reduction=float(max(0.0, var_reduction)),
    )
