"""Narrative generation.

The language model turns a validated payload into executive prose. It is
deliberately given the numbers pre-formatted, with an instruction to use only
those figures -- but instruction is not enforcement, which is why the guard
exists downstream.

``LLMClient`` is a small protocol so a real Anthropic client drops in for the
offline ``TemplateClient`` used in tests and the example. The template client
is deterministic and always faithful, which lets the example and CI run without
network or credentials while still exercising the guard.
"""

from __future__ import annotations

from typing import Protocol

from .types import InsightPayload


class LLMClient(Protocol):
    def complete(self, system: str, user: str) -> str: ...


def _format_payload_for_prompt(payload: InsightPayload) -> str:
    s = payload.sizing
    lines = [
        f"Headline metric: {payload.headline_metric}",
        f"Opportunity (point): {s.point_estimate:,.0f}",
        f"Opportunity {int(s.confidence * 100)}% CI: "
        f"{s.ci_low:,.0f} to {s.ci_high:,.0f}",
    ]
    for f in payload.figures:
        lines.append(f"{f.label or f.key}: {f.value}")
    return "\n".join(lines)


SYSTEM_PROMPT = (
    "You are an analytics writer. Write a concise executive insight of at most "
    "four sentences. You may ONLY state numbers that appear in the provided "
    "figures. Do not invent, extrapolate, or round beyond one significant "
    "figure of the given values. Do not introduce any number not listed."
)


def build_user_prompt(payload: InsightPayload) -> str:
    return (
        "Write the insight using only these validated figures:\n\n"
        + _format_payload_for_prompt(payload)
    )


def generate_narrative(payload: InsightPayload, client: LLMClient) -> str:
    """Ask the client for prose given the validated payload."""
    return client.complete(SYSTEM_PROMPT, build_user_prompt(payload))


class TemplateClient:
    """Offline, deterministic, always-faithful client.

    Fills a fixed template from the payload. Used for the example and tests so
    the full pipeline -- including the guard -- runs without network access.
    Swap in a real client for production prose.
    """

    def complete(self, system: str, user: str) -> str:  # noqa: ARG002
        return _TEMPLATE_MARKER


# The pipeline substitutes real figures into this template when using the
# TemplateClient path (see pipeline.render_template).
_TEMPLATE_MARKER = "__TEMPLATE__"


def render_template(payload: InsightPayload) -> str:
    """Deterministic faithful narrative, built directly from the payload."""
    s = payload.sizing
    conv = s.assumptions["relative_uplift"]
    return (
        f"The {payload.headline_metric} change represents an estimated annual "
        f"opportunity of ${s.point_estimate:,.0f} "
        f"({int(s.confidence * 100)}% CI ${s.ci_low:,.0f}-${s.ci_high:,.0f}). "
        f"It is driven by a {conv:.1%} relative uplift applied to the affected "
        f"funnel. We recommend prioritising the change and validating the "
        f"uplift assumption in a controlled test before full rollout."
    )
