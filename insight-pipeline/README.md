# insight-pipeline

LLM-assisted opportunity sizing that a finance team can actually trust. The
premise is simple and strict: **a language model may phrase numbers, but it may
never produce them, and nothing ships until every figure in the prose has been
proven to trace back to a deterministic calculation.**

Most "AI writes your insight" tooling inverts this — it lets the model both
reason and narrate, and hopes the numbers are right. This pipeline separates the
two and puts a guard between them.

## The flow

```
   compute  ──▶  narrate  ──▶  guard  ──▶  ship
 (deterministic) (LLM phrases)  (verify)   (or regenerate / fail)
```

1. **Compute.** `sizing.py` calculates the annualised opportunity in plain,
   auditable Python and attaches a **bootstrap confidence interval** — the
   headline number arrives with honest uncertainty, not false precision.
2. **Narrate.** The LLM receives the pre-computed, pre-formatted figures with an
   instruction to use only those. Instruction is not enforcement, which is the
   whole reason for step 3.
3. **Guard.** `guard.py` extracts *every* numeric token from the generated prose
   — currency (`$1.2M`, `£312K`), percentages (`5.4%`), grouped integers
   (`1,234,567`) — and asserts each one matches a value in the validated payload
   within a rounding tolerance. One unexplained number fails the check.
4. **Ship or regenerate.** On failure the pipeline regenerates; after a limit it
   fails loudly. It will never emit a narrative containing a hallucinated figure.

## Quick start

```bash
pip install -e ".[dev]"
python examples/run_pipeline.py    # runs fully offline
pytest
```

```python
from insight_pipeline import size_opportunity, InsightPayload, Figure, run

sizing = size_opportunity(
    affected_traffic=2_000_000, baseline_rate=0.18,
    relative_uplift=0.05, conversion_values=order_values,
)
payload = InsightPayload("listing-page filter", sizing,
                         figures=[Figure("annual_uplift", 312_000, "currency")])

result = run(payload)          # deterministic template client by default
assert result.shipped and result.guard.ok
print(result.narrative)
```

## Plugging in a real model

`narrative.py` defines a one-method `LLMClient` protocol, so a real client drops
in without touching the guard:

```python
import anthropic
from insight_pipeline import run, InsightPayload

class ClaudeClient:
    def __init__(self):
        self._client = anthropic.Anthropic()
    def complete(self, system: str, user: str) -> str:
        msg = self._client.messages.create(
            model="claude-sonnet-4-6", max_tokens=400,
            system=system, messages=[{"role": "user", "content": user}],
        )
        return "".join(b.text for b in msg.content if b.type == "text")

result = run(payload, client=ClaudeClient())
```

The offline `TemplateClient` is the default so the example and CI run without
network or credentials while still exercising the guard.

## What the tests prove

The suite asserts the *property*, not just execution: a faithful narrative
passes, a narrative containing `$9.9M` (which appears nowhere in the payload) is
caught, incidental small integers ("4 regions") are not flagged, and a client
that *always* fabricates a number is never shipped after `max_attempts`.

## Why this reads as senior

The interesting engineering isn't calling an LLM — it's refusing to trust it.
Separating computation from phrasing, then enforcing that separation with an
independent numeric check and a regenerate-or-fail loop, is what turns a
plausible demo into something you'd let near a real revenue number.
