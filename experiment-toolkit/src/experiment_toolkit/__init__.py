"""experiment-toolkit: rigorous A/B analysis primitives.

A small, well-tested library for reading online experiments the way they
should be read: guardrail the allocation, reduce variance, use the correct
unit of analysis, correct for multiple testing, and end on a decision.
"""

from __future__ import annotations

from .srm import check_srm, SRMResult, DEFAULT_SRM_ALPHA
from .cuped import apply_cuped, CUPEDResult
from .delta_method import (
    ratio_estimate,
    compare_ratios,
    RatioEstimate,
    RatioComparison,
)
from .power import (
    required_sample_size,
    minimum_detectable_effect,
    SampleSizeResult,
)
from .corrections import benjamini_hochberg, CorrectedMetric
from .experiment import analyze, MetricSpec, Readout

__version__ = "0.1.0"

__all__ = [
    "check_srm",
    "SRMResult",
    "DEFAULT_SRM_ALPHA",
    "apply_cuped",
    "CUPEDResult",
    "ratio_estimate",
    "compare_ratios",
    "RatioEstimate",
    "RatioComparison",
    "required_sample_size",
    "minimum_detectable_effect",
    "SampleSizeResult",
    "benjamini_hochberg",
    "CorrectedMetric",
    "analyze",
    "MetricSpec",
    "Readout",
    "__version__",
]
