"""Sample Ratio Mismatch (SRM) guardrail.

An SRM check answers a question that must be asked *before* anyone reads a
result: did users actually land in the buckets we intended? If a 50/50 split
arrives as 50.4/49.6 on ten million users, that tiny skew is astronomically
unlikely under correct randomisation and almost always signals a broken
assignment, logging, or filtering step upstream. A readout on SRM-affected
data is not conservative or noisy -- it is invalid, and no amount of
downstream sophistication rescues it.

The test is a chi-squared goodness-of-fit of observed counts against the
intended allocation. We deliberately use a *strict* alpha (1e-3 by default),
because an SRM alarm should fire only on genuine plumbing failures, not on
ordinary sampling noise.
"""

from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Mapping, Sequence

from scipy import stats

# A deliberately strict threshold: SRM is a plumbing alarm, not a metric read.
DEFAULT_SRM_ALPHA = 1e-3


@dataclass(frozen=True)
class SRMResult:
    """Outcome of a sample-ratio-mismatch check."""

    p_value: float
    chi_square: float
    observed: dict[str, int]
    expected: dict[str, float]
    alpha: float
    mismatch: bool

    @property
    def verdict(self) -> str:
        if self.mismatch:
            return (
                "SRM DETECTED -- do not read this experiment. Investigate "
                "assignment, logging, and filtering before trusting any metric."
            )
        return "No sample ratio mismatch detected; allocation looks healthy."


def check_srm(
    observed_counts: Mapping[str, int],
    allocation: Mapping[str, float] | None = None,
    alpha: float = DEFAULT_SRM_ALPHA,
) -> SRMResult:
    """Run a chi-squared SRM check on per-variant exposure counts.

    Args:
        observed_counts: exposures per variant, e.g. {"control": 500123,
            "treatment": 499877}.
        allocation: intended split per variant. Need not sum to 1; it is
            normalised internally. Defaults to an equal split across the
            observed variants.
        alpha: significance threshold. A *low* value here is intentional.

    Returns:
        An :class:`SRMResult`. Inspect ``.mismatch`` and ``.verdict``.
    """
    if not observed_counts:
        raise ValueError("observed_counts must contain at least one variant.")

    variants = list(observed_counts.keys())
    observed = [float(observed_counts[v]) for v in variants]
    total = sum(observed)
    if total <= 0:
        raise ValueError("Total exposures must be positive.")

    if allocation is None:
        weights = [1.0 / len(variants)] * len(variants)
    else:
        missing = set(variants) - set(allocation.keys())
        if missing:
            raise ValueError(f"allocation is missing variants: {sorted(missing)}")
        raw = [float(allocation[v]) for v in variants]
        weight_total = sum(raw)
        if weight_total <= 0:
            raise ValueError("allocation weights must sum to a positive number.")
        weights = [w / weight_total for w in raw]

    expected = [w * total for w in weights]
    chi_sq, p_value = stats.chisquare(f_obs=observed, f_exp=expected)

    return SRMResult(
        p_value=float(p_value),
        chi_square=float(chi_sq),
        observed={v: int(observed_counts[v]) for v in variants},
        expected={v: e for v, e in zip(variants, expected)},
        alpha=alpha,
        mismatch=bool(p_value < alpha),
    )
