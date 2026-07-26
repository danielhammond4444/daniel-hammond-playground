"""Worked example: guarded opportunity sizing, end to end, offline.

    python examples/run_pipeline.py

Computes an opportunity with a bootstrap CI, generates a faithful narrative via
the offline template client, and shows the guard passing. Then it demonstrates
the guard catching a fabricated figure.
"""

from __future__ import annotations

import numpy as np

from insight_pipeline import (
    Figure,
    InsightPayload,
    size_opportunity,
    verify_narrative,
    run,
)


def main() -> None:
    rng = np.random.default_rng(0)
    conversion_values = np.clip(rng.normal(55, 12, 1_000), 5, None)

    sizing = size_opportunity(
        affected_traffic=2_000_000,
        baseline_rate=0.18,
        relative_uplift=0.05,
        conversion_values=conversion_values,
    )
    payload = InsightPayload(
        headline_metric="listing-page filter",
        sizing=sizing,
        figures=[Figure("annual_revenue_uplift", 312_000, "currency", "Annual uplift")],
    )

    result = run(payload)
    print("=== Guarded insight ===")
    print(result.narrative)
    print(f"\nshipped={result.shipped}  attempts={result.attempts}")
    print(result.guard.reason)

    print("\n=== Guard catching a hallucination ===")
    bad = "This filter is worth $9.9M a year, easily our biggest win."
    check = verify_narrative(bad, payload.allowed_values())
    print(f"narrative: {bad}")
    print(f"passed={check.ok} -> {check.reason}")


if __name__ == "__main__":
    main()
