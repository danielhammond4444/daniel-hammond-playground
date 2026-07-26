# experiment-toolkit

A small, tested library for reading online experiments the way they should be
read. It exists because most A/B analyses fail not on the plotting but on four
decisions made before anyone looks at a chart: *did the split even work, is the
variance as low as it could be, is the variance estimate honest about the unit
of analysis, and how many metrics am I quietly testing at once?* Get those
wrong and a confident dashboard ships noise.

This is the reference implementation I reach for when setting analysis
standards across a team.

## The decision it encodes

A readout runs in a fixed order, and the order *is* the discipline:

1. **Guardrail the allocation (SRM).** A chi-squared check on the observed
   split against intent, at a deliberately strict `alpha = 1e-3`. If it fails,
   we stop. A sample-ratio mismatch means the plumbing is broken; no downstream
   sophistication rescues an invalid assignment.
2. **Reduce variance (CUPED).** Regress out a pre-period covariate. A covariate
   correlated at 0.7 with the in-experiment metric buys roughly a 50% variance
   cut — equivalent to doubling traffic, for free, without biasing the estimate.
3. **Use the correct unit of analysis (delta method).** When users are
   randomised but the metric is *per session* or *per order*, treating each
   session as independent understates the standard error and ships changes on
   noise. The delta method keeps the user as the unit and propagates the
   within-user correlation correctly. This is the bug most analyses never
   notice.
4. **Correct the scorecard (Benjamini–Hochberg).** Twenty null metrics at
   `alpha = 0.05` throw ~one false winner by chance. BH controls the false
   discovery rate without Bonferroni's power destruction.
5. **End on a recommendation, not a p-value.** `SHIP` / `HOLD` / `ITERATE` /
   `DO NOT SHIP`, with guardrail breaches blocking an otherwise-positive
   primary.

## Quick start

```bash
pip install -e ".[dev]"
python examples/analyze_experiment.py
pytest
```

```python
from experiment_toolkit import analyze, MetricSpec

readout = analyze(
    df,                       # one row per randomised user
    variant_col="variant",
    metrics=[
        MetricSpec("conversion", numerator="converted"),
        MetricSpec("revenue_per_user", numerator="revenue", covariate="pre_revenue"),
        MetricSpec("latency_ms", numerator="latency_ms", is_guardrail=True),
    ],
    primary="conversion",
)
print(readout.summary())
```

## What each module is for

| Module | Responsibility |
| --- | --- |
| `srm.py` | Sample-ratio-mismatch guardrail (chi-squared, strict alpha). |
| `cuped.py` | Pre-period variance reduction; reports the effective sample multiplier. |
| `delta_method.py` | Ratio-metric point estimate and variance under the correct unit of analysis. |
| `power.py` | Sample sizing (before) and minimum detectable effect (after a flat read). |
| `corrections.py` | Benjamini–Hochberg FDR control across the metric scorecard. |
| `experiment.py` | Composes the above into a decision-oriented `Readout`. |

## Design choices worth defending

- **Strict SRM alpha.** An SRM alarm should fire on genuine plumbing failures,
  not ordinary noise, so its threshold is decoupled from the metric alpha.
- **Pooled theta for CUPED.** `theta` is estimated on pooled data so the
  adjustment cannot leak treatment signal.
- **FDR over FWER by default.** Experiment scorecards are large; Bonferroni
  throws away real wins. BH keeps the shipped-on-noise rate honest while
  preserving power.
- **Typed, tested, linted.** `mypy`, `ruff`, and `pytest` run in CI on 3.11 and
  3.12. The tests assert statistical correctness (SRM fires on a skew, CUPED
  cuts variance, the delta method recovers a known ratio), not merely that the
  code executes.

## Scope and honest limitations

This is a focused reference, not a platform. Ratio-metric CUPED, sequential
testing / always-valid inference, and variance-reduction via ML (MLRATE) are
deliberately out of scope and noted where relevant in the code. The point is to
make the *correct* default path short and the *incorrect* one hard to reach.
