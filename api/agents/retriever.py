"""
agents/retriever.py
-------------------
RETRIEVER AGENT – "Fetch and Rank"

Responsibilities:
  1. Receive a StructuredProfile from the Planner
  2. Call the scheme_tool to filter + rank schemes
  3. Optionally expand or re-rank results using LLM-generated search terms
  4. Return a clean dict of top_schemes / other_schemes for the Advisor

The Retriever owns the tool layer. It orchestrates tool calls and surfaces
results in a form ready for advisory processing.
"""

import logging
from typing import List, Dict, Any

from models.schemas import StructuredProfile, SchemeResult
from tools.scheme_tool import find_eligible_schemes

logger = logging.getLogger(__name__)


class RetrieverAgent:
    """
    Calls the scheme filtering tool and optionally applies secondary
    LLM-based re-ranking or keyword expansion.
    """

    def __init__(self, llm=None):
        """
        Args:
            llm: Optional LLM wrapper for LLM-assisted re-ranking (not used
                 by default – rule-based scoring is sufficient and cheaper).
        """
        self.llm = llm

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def retrieve(self, profile: StructuredProfile) -> Dict[str, List[SchemeResult]]:
        """
        Main method. Calls the scheme tool and returns ranked results.

        Args:
            profile: Normalised StructuredProfile from the Planner Agent.

        Returns:
            {
                "top_schemes":   List[SchemeResult],
                "other_schemes": List[SchemeResult],
                "total_found":   int
            }
        """
        logger.info(
            f"[Retriever] Fetching schemes for category={profile.category}, "
            f"income={profile.income}, state={profile.state}"
        )

        # --- Primary tool call ---
        results = find_eligible_schemes(profile)
        top    = results["top_schemes"]
        others = results["other_schemes"]
        total  = len(top) + len(others)

        logger.info(f"[Retriever] Found {total} eligible schemes (top={len(top)}, other={len(others)})")

        # --- Fallback when no results (relaxed search) ---
        if total == 0 and profile.category is not None:
            logger.info("[Retriever] No results with strict filter; trying category-only relaxed search")
            relaxed_profile = StructuredProfile(
                age=None,
                income=None,
                state=None,
                category=profile.category,
                gender=profile.gender,
                name=profile.name,
                missing_fields=profile.missing_fields,
                profile_complete=False,
            )
            relaxed_results = find_eligible_schemes(relaxed_profile)
            top    = relaxed_results["top_schemes"]
            others = relaxed_results["other_schemes"]
            total  = len(top) + len(others)
            logger.info(f"[Retriever] Relaxed search returned {total} schemes")

        return {
            "top_schemes":   top,
            "other_schemes": others,
            "total_found":   total,
        }
