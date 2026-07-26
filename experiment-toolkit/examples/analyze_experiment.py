"""Worked example: read a synthetic checkout experiment end to end.

Run from the repo root after `pip install -e .`:

    python examples/analyze_experiment.py

It generates a realistic per-user dataset (with a pre-period covariate and a
guardrail metric), then produces a decision-oriented readout.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from experiment_toolkit import analyze, MetricSpec


def make_dataset(seed: int = 42, n_per_arm: int = 20_000) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    def arm(label: str, conv_rate: float, aov: float) -> pd.DataFrame:
        pre_spend = rng.gamma(shape=2.0, scale=25.0, size=n_per_arm)
        # In-experiment spend is correlated with pre-period spend (CUPED gain).
        spend = 0.6 * pre_spend + rng.gamma(2.0, aov / 2.0, n_per_arm)
        return pd.DataFrame(
            {
                "variant": label,
                "converted": rng.binomial(1, conv_rate, n_per_arm),
                "revenue": spend,
                "pre_revenue": pre_spend,
                # Guardrail: page-load latency (lower is better).
                "latency_ms": rng.normal(420, 60, n_per_arm),
            }
        )

    control = arm("control", conv_rate=0.180, aov=55.0)
    treatment = arm("treatment", conv_rate=0.196, aov=55.0)
    return pd.concat([control, treatment], ignore_index=True)


def main() -> None:
    df = make_dataset()

    readout = analyze(
        df,
        variant_col="variant",
        metrics=[
            MetricSpec(name="conversion", numerator="converted"),
            MetricSpec(name="revenue_per_user", numerator="revenue", covariate="pre_revenue"),
            MetricSpec(name="latency_ms", numerator="latency_ms", is_guardrail=True),
        ],
        primary="conversion",
    )

    print(readout.summary())


if __name__ == "__main__":
    main()
