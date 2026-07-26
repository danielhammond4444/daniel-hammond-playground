"""Tests for experiment-toolkit.

These assert statistical *correctness*, not just that code runs: SRM fires on a
skewed split and stays quiet on a fair one, CUPED reduces variance in the
presence of a correlated covariate, the delta method recovers a known ratio,
sample-size and MDE are internally consistent, and BH behaves at the extremes.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from experiment_toolkit import (
    check_srm,
    apply_cuped,
    ratio_estimate,
    compare_ratios,
    required_sample_size,
    minimum_detectable_effect,
    benjamini_hochberg,
    analyze,
    MetricSpec,
)


def test_srm_quiet_on_fair_split():
    result = check_srm({"control": 100_000, "treatment": 100_100})
    assert not result.mismatch
    assert result.p_value > 0.05


def test_srm_fires_on_skewed_split():
    # A 51/49 skew on a million users is astronomically unlikely under 50/50.
    result = check_srm({"control": 510_000, "treatment": 490_000})
    assert result.mismatch
    assert result.p_value < 1e-3


def test_srm_respects_intended_allocation():
    # 90/10 split matching a 90/10 intent should be clean.
    result = check_srm(
        {"control": 900_000, "treatment": 100_000},
        allocation={"control": 0.9, "treatment": 0.1},
    )
    assert not result.mismatch


def test_cuped_reduces_variance_with_correlated_covariate():
    rng = np.random.default_rng(0)
    x = rng.normal(size=10_000)
    y = 0.8 * x + rng.normal(scale=0.6, size=10_000)  # strongly correlated
    result = apply_cuped(y, x)
    assert result.variance_reduction > 0.4
    # CUPED must not shift the mean (unbiasedness).
    assert np.isclose(result.adjusted.mean(), y.mean(), atol=1e-9)


def test_cuped_noop_on_uncorrelated_covariate():
    rng = np.random.default_rng(1)
    y = rng.normal(size=5_000)
    x = rng.normal(size=5_000)
    result = apply_cuped(y, x)
    assert result.variance_reduction < 0.05


def test_ratio_estimate_recovers_known_ratio():
    num = np.array([2.0, 4.0, 6.0, 8.0])
    den = np.array([1.0, 2.0, 3.0, 4.0])
    est = ratio_estimate(num, den)
    assert np.isclose(est.ratio, 2.0)
    assert est.variance >= 0.0


def test_compare_ratios_detects_real_lift():
    rng = np.random.default_rng(2)
    # Control ~0.20 conversion-per-session, treatment ~0.24.
    c_sessions = rng.integers(1, 6, size=5_000)
    t_sessions = rng.integers(1, 6, size=5_000)
    c_conv = rng.binomial(c_sessions, 0.20)
    t_conv = rng.binomial(t_sessions, 0.24)
    result = compare_ratios(c_conv, c_sessions, t_conv, t_sessions)
    assert result.relative_effect > 0
    assert result.p_value < 0.01


def test_sample_size_and_mde_are_consistent():
    ss = required_sample_size(baseline_rate=0.12, relative_mde=0.05)
    # At exactly the sizing traffic, recovered MDE should be close to 5%.
    mde = minimum_detectable_effect(0.12, ss.per_variant)
    assert abs(mde - 0.05) < 0.01


def test_bh_flags_none_when_all_null():
    corrected = benjamini_hochberg([("a", 0.4), ("b", 0.6), ("c", 0.9)])
    assert all(not c.significant for c in corrected)


def test_bh_is_less_strict_than_bonferroni():
    pvals = [("m1", 0.001), ("m2", 0.02), ("m3", 0.03), ("m4", 0.9)]
    corrected = benjamini_hochberg(pvals, fdr=0.05)
    flagged = {c.name for c in corrected if c.significant}
    # Bonferroni at 0.05/4 = 0.0125 would flag only m1; BH should flag more.
    assert "m1" in flagged
    assert len(flagged) >= 2


def test_end_to_end_readout_ships_on_clean_positive():
    rng = np.random.default_rng(3)
    n = 8_000
    df = pd.DataFrame(
        {
            "variant": ["control"] * n + ["treatment"] * n,
            "converted": np.concatenate(
                [rng.binomial(1, 0.20, n), rng.binomial(1, 0.235, n)]
            ),
        }
    )
    readout = analyze(
        df,
        variant_col="variant",
        metrics=[MetricSpec(name="conversion", numerator="converted")],
        primary="conversion",
    )
    assert not readout.srm.mismatch
    assert readout.recommendation.startswith("SHIP")


def test_end_to_end_blocks_on_srm():
    rng = np.random.default_rng(4)
    df = pd.DataFrame(
        {
            "variant": ["control"] * 9_000 + ["treatment"] * 6_000,
            "converted": rng.binomial(1, 0.2, 15_000),
        }
    )
    readout = analyze(
        df,
        variant_col="variant",
        metrics=[MetricSpec(name="conversion", numerator="converted")],
        primary="conversion",
    )
    assert readout.srm.mismatch
    assert "DO NOT SHIP" in readout.recommendation


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
