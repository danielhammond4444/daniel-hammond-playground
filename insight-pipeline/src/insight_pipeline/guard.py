"""The numeric guard.

This is what makes an LLM-written insight trustworthy instead of plausible. The
language model is allowed to phrase numbers; it is never trusted to *produce*
them. After generation, the guard extracts every numeric token from the prose
and asserts each one traces back to a value in the validated payload (within a
rounding tolerance). A single unexplained number fails the check, and the
pipeline regenerates rather than shipping a hallucinated figure.

Parsing handles the ways numbers actually appear in analyst prose:
currency (`$1.2M`, `£312K`), percentages (`5.4%`), and grouped integers
(`1,234,567`), including magnitude suffixes (K/M/B/bn).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .types import Figure

# Matches money, percentages, and grouped/suffixed numbers.
_NUMBER_RE = re.compile(
    r"""
    (?P<currency>[$£€])?\s?
    (?P<num>\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)
    \s?(?P<suffix>%|bn|k|m|b|thousand|million|billion)?
    """,
    re.IGNORECASE | re.VERBOSE,
)

_SUFFIX_MULT = {
    "k": 1e3, "thousand": 1e3,
    "m": 1e6, "million": 1e6,
    "b": 1e9, "bn": 1e9, "billion": 1e9,
}


@dataclass(frozen=True)
class ExtractedNumber:
    raw: str
    value: float
    is_percent: bool


@dataclass(frozen=True)
class GuardResult:
    ok: bool
    unmatched: list[ExtractedNumber]
    matched: list[ExtractedNumber]

    @property
    def reason(self) -> str:
        if self.ok:
            return "All numeric claims trace to the validated payload."
        offenders = ", ".join(f"'{n.raw}'" for n in self.unmatched)
        return f"Unverified number(s) in narrative: {offenders}"


def extract_numbers(text: str) -> list[ExtractedNumber]:
    """Pull every numeric token from prose, normalised to base units."""
    out: list[ExtractedNumber] = []
    for m in _NUMBER_RE.finditer(text):
        raw = m.group(0).strip()
        num = float(m.group("num").replace(",", ""))
        suffix = (m.group("suffix") or "").lower()
        is_percent = suffix == "%"
        if is_percent:
            value = num / 100.0
        else:
            value = num * _SUFFIX_MULT.get(suffix, 1.0)
        out.append(ExtractedNumber(raw=raw, value=value, is_percent=is_percent))
    return out


def _matches_any(
    n: ExtractedNumber, allowed: list[Figure], rel_tol: float, ignore_below: float
) -> bool:
    # Small bare integers (years, counts like "three regions") are incidental
    # phrasing, not claims about the payload; don't demand provenance for them.
    if not n.is_percent and n.value < ignore_below and float(n.value).is_integer():
        return True
    for fig in allowed:
        target = fig.value
        if target == 0:
            if abs(n.value) < 1e-9:
                return True
            continue
        if abs(n.value - target) <= rel_tol * abs(target):
            return True
    return False


def verify_narrative(
    text: str,
    allowed: list[Figure],
    rel_tol: float = 0.02,
    ignore_below: float = 100.0,
) -> GuardResult:
    """Check that every number in ``text`` matches an allowed payload value.

    Args:
        text: the generated narrative.
        allowed: the figures a faithful narrative may state
            (see ``InsightPayload.allowed_values``).
        rel_tol: relative tolerance to absorb rounding in prose
            (e.g. "$1.2M" for 1,193,500).
        ignore_below: bare integers below this are treated as incidental
            phrasing and not required to trace to the payload.

    Returns:
        A :class:`GuardResult`; ``ok`` is False if any number is unverified.
    """
    extracted = extract_numbers(text)
    matched, unmatched = [], []
    for n in extracted:
        if _matches_any(n, allowed, rel_tol, ignore_below):
            matched.append(n)
        else:
            unmatched.append(n)
    return GuardResult(ok=not unmatched, unmatched=unmatched, matched=matched)
