"""End-to-end experiment readout.

This module composes the primitives -- SRM guardrail, CUPED, delta-method
ratio inference, and FDR correction -- into a single readout that ends in a
*decision*, not a p-value. The order of operations encodes the analytical
discipline:

  1. Check SRM first. If it fails, stop; nothing else is trustworthy.
  2. Reduce variance with CUPED where a pre-period covariate exists.
  3. Estimate each metric with the correct variance for its unit of analysis.
  4. Correct across the scorecard for multiple testing.
  5. Translate the primary metric into a ship / hold / iterate recommendation.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .srm import check_srm, SRMResult
from .cuped import apply_cuped
from .delta_method import compare_ratios, RatioComparison
from .corrections import benjamini_hochberg, CorrectedMetric


@dataclass
class MetricSpec:
    """Declares how a single metric is measured.

    A ratio metric supplies ``numerator`` and ``denominator`` columns. A simple
    mean metric supplies only ``numerator`` (denominator defaults to 1 per
    unit, recovering the ordinary mean as a ratio).
    """

    name: str
    numerator: str
    denominator: str | None = None
    covariate: str | None = None  # pre-period column for CUPED
    is_guardrail: bool = False


@dataclass
class Readout:
    srm: SRMResult
    primary: str
    metrics: dict[str, RatioComparison]
    corrected: list[CorrectedMetric]
    recommendation: str
    notes: list[str] = field(default_factory=list)

    def summary(self) -> str:
        lines = [f"SRM: {self.srm.verdict}", ""]
        for cm in self.corrected:
            comp = self.metrics[cm.name]
            flag = "*" if cm.name == self.primary else " "
            sig = "SIG" if cm.significant else "ns"
            lines.append(
                f"{flag} {cm.name:<28} lift={comp.relative_effect:+.2%} "
                f"p={cm.p_value:.4f} adj_p={cm.adjusted_p_value:.4f} [{sig}]"
            )
        lines += ["", f"Recommendation: {self.recommendation}"]
        lines += [f"Note: {n}" for n in self.notes]
        return "\n".join(lines)


def _one_col_ratio(df: pd.DataFrame, spec: MetricSpec) -> tuple[np.ndarray, np.ndarray]:
    num = df[spec.numerator].to_numpy(dtype=float)
    if spec.denominator is None:
        den = np.ones_like(num)
    else:
        den = df[spec.denominator].to_numpy(dtype=float)
    return num, den


def analyze(
    df: pd.DataFrame,
    variant_col: str,
    metrics: list[MetricSpec],
    primary: str,
    control_label: str = "control",
    treatment_label: str = "treatment",
    allocation: dict[str, float] | None = None,
    fdr: float = 0.05,
) -> Readout:
    """Run a full experiment readout on a per-unit dataframe.

    Args:
        df: one row per randomisation unit (user), including a variant column
            and the columns referenced by each :class:`MetricSpec`.
        variant_col: column holding the variant label per unit.
        metrics: metric specifications to evaluate.
        primary: name of the decision metric among ``metrics``.
        control_label / treatment_label: variant labels to compare.
        allocation: intended split for the SRM check.
        fdr: target false discovery rate for the scorecard.
    """
    if primary not in {m.name for m in metrics}:
        raise ValueError(f"primary metric '{primary}' is not in the metric list.")

    counts = df[variant_col].value_counts().to_dict()
    srm = check_srm(counts, allocation=allocation)

    ctrl_df = df[df[variant_col] == control_label]
    treat_df = df[df[variant_col] == treatment_label]
    if len(ctrl_df) == 0 or len(treat_df) == 0:
        raise ValueError("Both control and treatment must have observations.")

    comparisons: dict[str, RatioComparison] = {}
    notes: list[str] = []

    for spec in metrics:
        c_num, c_den = _one_col_ratio(ctrl_df, spec)
        t_num, t_den = _one_col_ratio(treat_df, spec)

        # Apply CUPED to the numerator when a pre-period covariate is given and
        # the metric is a simple mean (denominator == 1). Ratio-metric CUPED is
        # possible but out of scope for this reference implementation.
        if spec.covariate is not None and spec.denominator is None:
            pooled_cov = np.concatenate(
                [ctrl_df[spec.covariate].to_numpy(float),
                 treat_df[spec.covariate].to_numpy(float)]
            )
            pooled_y = np.concatenate([c_num, t_num])
            theta = float(
                np.cov(pooled_cov, pooled_y, ddof=1)[0, 1] / np.var(pooled_cov, ddof=1)
            )
            c_num = apply_cuped(c_num, ctrl_df[spec.covariate].to_numpy(float), theta).adjusted
            t_num = apply_cuped(t_num, treat_df[spec.covariate].to_numpy(float), theta).adjusted
            notes.append(f"CUPED applied to '{spec.name}' (theta={theta:.3f}).")

        comparisons[spec.name] = compare_ratios(c_num, c_den, t_num, t_den)

    corrected = benjamini_hochberg(
        [(name, comp.p_value) for name, comp in comparisons.items()], fdr=fdr
    )
    corrected_by_name = {cm.name: cm for cm in corrected}

    recommendation = _recommend(
        srm=srm,
        primary=primary,
        primary_comp=comparisons[primary],
        primary_corrected=corrected_by_name[primary],
        guardrails={
            m.name: corrected_by_name[m.name] for m in metrics if m.is_guardrail
        },
        guard_comps=comparisons,
    )

    return Readout(
        srm=srm,
        primary=primary,
        metrics=comparisons,
        corrected=corrected,
        recommendation=recommendation,
        notes=notes,
    )


def _recommend(
    srm: SRMResult,
    primary: str,
    primary_comp: RatioComparison,
    primary_corrected: CorrectedMetric,
    guardrails: dict[str, CorrectedMetric],
    guard_comps: dict[str, RatioComparison],
) -> str:
    if srm.mismatch:
        return "DO NOT SHIP -- sample ratio mismatch invalidates the readout."

    # A guardrail that moved significantly in the wrong direction blocks a ship.
    breached = [
        name
        for name, cm in guardrails.items()
        if cm.significant and guard_comps[name].relative_effect < 0
    ]
    if breached:
        return (
            f"HOLD -- primary looks positive but guardrail(s) regressed: "
            f"{', '.join(breached)}. Escalate the trade-off before shipping."
        )

    if not primary_corrected.significant:
        return (
            f"ITERATE -- '{primary}' is not significant after correction "
            f"(adj p={primary_corrected.adjusted_p_value:.3f}). Either the "
            "effect is smaller than hoped or the test is underpowered."
        )

    direction = "positive" if primary_comp.relative_effect > 0 else "negative"
    if direction == "negative":
        return (
            f"DO NOT SHIP -- '{primary}' moved significantly negative "
            f"({primary_comp.relative_effect:+.2%})."
        )

    return (
        f"SHIP -- '{primary}' up {primary_comp.relative_effect:+.2%} "
        f"(95% CI on absolute effect [{primary_comp.ci_low:+.4f}, "
        f"{primary_comp.ci_high:+.4f}], adj p={primary_corrected.adjusted_p_value:.3f}), "
        "no guardrail breach."
    )
