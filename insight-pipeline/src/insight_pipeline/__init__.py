"""insight-pipeline: LLM-assisted opportunity sizing you can trust.

Numbers are computed deterministically; the language model only phrases them;
a numeric guard refuses to ship any narrative containing a figure that doesn't
trace back to the validated payload.
"""

from __future__ import annotations

from .types import Figure, OpportunitySizing, InsightPayload
from .sizing import size_opportunity
from .guard import verify_narrative, extract_numbers, GuardResult, ExtractedNumber
from .narrative import (
    LLMClient,
    TemplateClient,
    generate_narrative,
    render_template,
    SYSTEM_PROMPT,
)
from .pipeline import run, InsightResult

__version__ = "0.1.0"

__all__ = [
    "Figure",
    "OpportunitySizing",
    "InsightPayload",
    "size_opportunity",
    "verify_narrative",
    "extract_numbers",
    "GuardResult",
    "ExtractedNumber",
    "LLMClient",
    "TemplateClient",
    "generate_narrative",
    "render_template",
    "SYSTEM_PROMPT",
    "run",
    "InsightResult",
    "__version__",
]
