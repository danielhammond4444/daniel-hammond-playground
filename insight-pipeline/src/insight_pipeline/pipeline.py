"""Pipeline: compute -> narrate -> guard -> (regenerate) -> ship.

The control flow is the whole idea. Numbers are computed deterministically,
the LLM only phrases them, and the guard refuses to pass any narrative
containing a number that doesn't trace back to the payload -- regenerating up
to a limit before failing loudly rather than shipping a hallucination.
"""

from __future__ import annotations

from dataclasses import dataclass

from .types import InsightPayload
from .narrative import (
    LLMClient,
    TemplateClient,
    generate_narrative,
    render_template,
    _TEMPLATE_MARKER,
)
from .guard import verify_narrative, GuardResult


@dataclass(frozen=True)
class InsightResult:
    narrative: str
    guard: GuardResult
    attempts: int
    shipped: bool


def run(
    payload: InsightPayload,
    client: LLMClient | None = None,
    max_attempts: int = 3,
    rel_tol: float = 0.02,
) -> InsightResult:
    """Produce a guarded insight from a validated payload.

    Args:
        payload: the deterministically-computed basis for the insight.
        client: an LLM client. Defaults to the offline ``TemplateClient``.
        max_attempts: how many times to regenerate on a guard failure before
            giving up.
        rel_tol: rounding tolerance passed to the guard.
    """
    client = client or TemplateClient()
    allowed = payload.allowed_values()

    last: GuardResult | None = None
    text = ""
    for attempt in range(1, max_attempts + 1):
        text = generate_narrative(payload, client)
        # The offline template client returns a marker; render the faithful
        # narrative deterministically from the payload in that case.
        if text == _TEMPLATE_MARKER:
            text = render_template(payload)

        last = verify_narrative(text, allowed, rel_tol=rel_tol)
        if last.ok:
            return InsightResult(
                narrative=text, guard=last, attempts=attempt, shipped=True
            )

    # Exhausted attempts: never ship an unverified narrative.
    assert last is not None
    return InsightResult(narrative=text, guard=last, attempts=max_attempts, shipped=False)
