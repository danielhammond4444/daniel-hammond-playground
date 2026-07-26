# Analytics portfolio — Daniel Hammond

Three focused repositories that demonstrate Lead-level analytical engineering.
Each is small on purpose: the signal is in the *judgement* — the decisions that
separate a senior analyst from a competent one — not in line count. All code is
typed, tested, and CI-ready; the two Python repos run offline out of the box.

Read each README as a decision narrative: the problem, the options, the
trade-off, and what I'd tell a stakeholder.

## The three repos

**1. `experiment-toolkit` — rigorous A/B analysis** *(SQL-adjacent stats in Python)*
The technical-depth centrepiece. SRM guardrails, CUPED variance reduction, the
delta method for ratio metrics (the unit-of-analysis bug most analyses miss),
power/MDE, and FDR correction — composed into a readout that ends in a *ship /
hold / iterate* decision. 12 tests assert statistical correctness, not just
execution. *Maps to: JET experimentation work; the Selfridges A/B Test Library.*

**2. `analytics-core` — dbt with metric contracts** *(SQL + dbt)*
The semantic-design piece. A layered dbt project built around one real failure:
a partner-satisfaction metric drifting because its definition was implicit. The
Lead move is a singular contract test that independently recomputes the metric
from source and fails CI if the definition regresses — literally the test that
would have caught the bug. *Maps to: the misdefined partner-satisfaction metric
I found and fixed at JET.*

**3. `insight-pipeline` — guarded LLM opportunity sizing** *(Python + LLM)*
The differentiator, on-brand with the AI Programme Lead work. Numbers are
computed deterministically with a bootstrap CI; the LLM only phrases them; a
numeric guard extracts every figure from the prose and refuses to ship any that
doesn't trace back to the calculation. *Maps to: multi-region impact sizing;
the AI Ambassador Programme.*

## Running them

```bash
# experiment-toolkit and insight-pipeline
pip install -e ".[dev]" && pytest && python examples/*.py

# analytics-core
dbt deps && dbt build
```

## The through-line

Together they tell one story: *I model data so its meaning has a single home,
I test rigorously enough to trust the result, and I turn that result into a
decision a stakeholder can act on — including when an LLM is in the loop.*

Data in all three is synthetic or public (the Olist e-commerce dataset), since
the original work was on proprietary systems.
