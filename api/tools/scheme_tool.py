"""
tools/scheme_tool.py
--------------------
Core tool layer: loads the schemes dataset and exposes a callable
that filters + ranks schemes against a user profile.

Design principles:
- Pure Python; no LLM involved here.
- Handles missing / partial user data gracefully.
- Returns SchemeResult objects (typed, not raw dicts).
"""

import json
import logging
from typing import List, Optional
from functools import lru_cache

from models.schemas import StructuredProfile, SchemeResult
from config.settings import SCHEMES_FILE, MAX_TOP_SCHEMES, MAX_OTHER_SCHEMES

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data loading (cached so the file is read only once per process lifetime)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _load_schemes() -> List[dict]:
    """Load and cache the schemes JSON dataset."""
    try:
        with open(SCHEMES_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        logger.info(f"Loaded {len(data)} schemes from {SCHEMES_FILE}")
        return data
    except FileNotFoundError:
        logger.error(f"Schemes file not found: {SCHEMES_FILE}")
        return []
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in schemes file: {e}")
        return []


# ---------------------------------------------------------------------------
# Scoring logic
# ---------------------------------------------------------------------------

def _score_scheme(scheme: dict, profile: StructuredProfile) -> Optional[float]:
    """
    Return a relevance score (float) if the scheme is eligible, else None.

    Scoring breakdown:
      +40  category match
      +30  income within limit
      +20  age within range
      +10  state match (bonus on top of 'all' base eligibility)

    A scheme is INELIGIBLE (returns None) only when a hard constraint is violated:
      - income > scheme max_income  (and income is known)
      - age outside [min_age, max_age] (and age is known)
      - category mismatch (and category is known)
    """
    score = 0.0

    # --- Category check ---
    if profile.category:
        if scheme.get("category") != profile.category:
            return None          # Hard mismatch; skip scheme
        score += 40
    # If category is unknown we keep the scheme but don't add points

    # --- Income check ---
    if profile.income is not None:
        if profile.income > scheme.get("max_income", float("inf")):
            return None          # Income too high; hard exclude
        # Reward being well within the limit (closer to 0% usage = higher score)
        ratio = profile.income / scheme["max_income"]
        score += 30 * (1 - ratio)   # 0–30 points
    else:
        score += 15              # Partial credit when income is unknown

    # --- Age check ---
    min_age = scheme.get("min_age", 0)
    max_age = scheme.get("max_age", 99)
    if profile.age is not None:
        if not (min_age <= profile.age <= max_age):
            return None          # Age outside valid range; hard exclude
        score += 20
    else:
        score += 10              # Partial credit when age is unknown

    # --- State bonus ---
    scheme_state = scheme.get("state", "all").lower()
    if scheme_state == "all":
        score += 5               # Base points; scheme available everywhere
    elif profile.state and profile.state.lower() == scheme_state:
        score += 10              # Bonus for state-specific match
    elif profile.state and scheme_state != "all":
        return None              # State-specific scheme that doesn't match

    return round(score, 2)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def find_eligible_schemes(profile: StructuredProfile) -> dict:
    """
    Filter and rank all schemes against the user profile.

    Returns:
        {
          "top_schemes":   List[SchemeResult],   # best matches
          "other_schemes": List[SchemeResult],   # remaining eligible
        }
    """
    all_schemes = _load_schemes()
    scored: List[tuple[float, SchemeResult]] = []

    for raw in all_schemes:
        score = _score_scheme(raw, profile)
        if score is None:
            continue             # Ineligible; skip

        result = SchemeResult(
            id=raw["id"],
            name=raw["name"],
            category=raw["category"],
            benefits=raw["benefits"],
            description=raw["description"],
            apply_link=raw["apply_link"],
            score=score,
            tags=raw.get("tags", []),
        )
        scored.append((score, result))

    # Sort descending by score
    scored.sort(key=lambda x: x[0], reverse=True)
    ranked = [r for _, r in scored]

    top    = ranked[:MAX_TOP_SCHEMES]
    others = ranked[MAX_TOP_SCHEMES: MAX_TOP_SCHEMES + MAX_OTHER_SCHEMES]

    logger.info(f"Eligible schemes: {len(ranked)} total | top={len(top)}, other={len(others)}")
    return {"top_schemes": top, "other_schemes": others}
