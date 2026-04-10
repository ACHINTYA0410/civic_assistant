"""
agents/advisor.py
-----------------
ADVISOR AGENT – "Explain and Guide"

Responsibilities:
  1. Receive the StructuredProfile and ranked scheme lists
  2. Call the LLM to generate:
       - Why each scheme matches this user
       - Step-by-step application guidance per scheme
       - An overall reasoning narrative
       - General next-step action items
  3. Return a fully enriched RecommendationResponse

The Advisor is the ONLY agent that directly uses the LLM for generation.
The Planner and Retriever are mostly deterministic – keeping LLM costs low.
"""

import json
import logging
import re
from typing import List, Dict, Any

from models.schemas import (
    StructuredProfile,
    SchemeResult,
    SchemeAdvice,
    RecommendationResponse,
)
from config.settings import LLM_PROVIDER

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Prompt templates
# ---------------------------------------------------------------------------

ADVISORY_PROMPT = """
You are a government scheme advisor for Indian citizens. Your job is to explain
government schemes in simple, empathetic language so that ordinary people understand
how they can benefit.

USER PROFILE:
- Name: {name}
- Age: {age}
- Annual Income: ₹{income}
- State: {state}
- Category: {category}
- Missing Information: {missing}

TOP ELIGIBLE SCHEMES:
{top_schemes_text}

OTHER ELIGIBLE SCHEMES:
{other_schemes_text}

YOUR TASK:
Generate a JSON response with this EXACT structure:

{{
  "top_schemes": [
    {{
      "name": "<scheme name>",
      "benefits": "<benefits from dataset>",
      "reason": "<1-2 sentences: why THIS user qualifies>",
      "next_steps": ["<step 1>", "<step 2>", "<step 3>"],
      "apply_link": "<apply_link from dataset>"
    }}
  ],
  "other_schemes": [
    {{
      "name": "<scheme name>",
      "benefits": "<benefits>",
      "reason": "<1 sentence why they qualify>",
      "next_steps": ["<step 1>", "<step 2>"],
      "apply_link": "<apply_link>"
    }}
  ],
  "reasoning": "<2-3 sentence narrative explaining overall eligibility and priorities>",
  "next_steps": ["<general action 1>", "<general action 2>", "<general action 3>"]
}}

RULES:
- Use simple, warm, encouraging language
- Keep 'reason' personalised to the user's actual profile values
- Provide realistic, actionable next_steps (not generic platitudes)
- Keep 'reasoning' narrative under 80 words
- Return ONLY valid JSON, no preamble, no markdown fences
""".strip()


# ---------------------------------------------------------------------------
# Advisor Agent
# ---------------------------------------------------------------------------

class AdvisorAgent:
    """
    Uses the LLM to convert raw scheme results into human-readable advice.
    Falls back to a rule-based response when LLM is unavailable.
    """

    def __init__(self, llm=None):
        self.llm = llm

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def advise(
        self,
        profile: StructuredProfile,
        retrieval: Dict[str, Any],
    ) -> RecommendationResponse:
        """
        Generate the final recommendation response.

        Args:
            profile:   StructuredProfile from Planner
            retrieval: Dict with keys top_schemes, other_schemes, total_found

        Returns:
            RecommendationResponse (fully typed Pydantic model)
        """
        top    = retrieval["top_schemes"]
        others = retrieval["other_schemes"]
        total  = retrieval["total_found"]

        # Build warnings
        warnings = self._build_warnings(profile, total)

        if total == 0:
            logger.warning("[Advisor] No schemes found; returning empty advisory")
            return RecommendationResponse(
                top_schemes=[],
                other_schemes=[],
                reasoning="We could not find any eligible schemes based on the provided profile. "
                          "Please ensure your category and income are filled in correctly.",
                next_steps=["Visit https://www.india.gov.in for a full list of schemes",
                            "Contact your nearest Common Service Centre (CSC) for in-person guidance"],
                warnings=warnings,
            )

        if self.llm is not None:
            return self._llm_advise(profile, top, others, warnings)
        else:
            logger.info("[Advisor] LLM not configured; using rule-based fallback")
            return self._rule_based_advise(profile, top, others, warnings)

    # ------------------------------------------------------------------
    # LLM path
    # ------------------------------------------------------------------

    def _llm_advise(
        self,
        profile: StructuredProfile,
        top: List[SchemeResult],
        others: List[SchemeResult],
        warnings: List[str],
    ) -> RecommendationResponse:
        """Call the LLM and parse its JSON response."""

        prompt = ADVISORY_PROMPT.format(
            name=profile.name or "User",
            age=profile.age or "Not provided",
            income=f"{profile.income:,}" if profile.income else "Not provided",
            state=profile.state or "Not provided",
            category=profile.category or "Not provided",
            missing=", ".join(profile.missing_fields) if profile.missing_fields else "None",
            top_schemes_text=self._format_schemes_for_prompt(top),
            other_schemes_text=self._format_schemes_for_prompt(others) or "None",
        )

        try:
            raw_response = self.llm.invoke(prompt).content.strip()
            # Strip accidental markdown fences
            raw_response = re.sub(r"^```(?:json)?", "", raw_response, flags=re.MULTILINE)
            raw_response = re.sub(r"```$", "", raw_response, flags=re.MULTILINE).strip()

            data = json.loads(raw_response)
            return RecommendationResponse(
                top_schemes=[SchemeAdvice(**s) for s in data.get("top_schemes", [])],
                other_schemes=[SchemeAdvice(**s) for s in data.get("other_schemes", [])],
                reasoning=data.get("reasoning", ""),
                next_steps=data.get("next_steps", []),
                warnings=warnings,
            )

        except (json.JSONDecodeError, KeyError, Exception) as e:
            logger.warning(f"[Advisor] LLM response parse failed: {e}; using rule-based fallback")
            return self._rule_based_advise(profile, top, others, warnings)

    # ------------------------------------------------------------------
    # Rule-based fallback
    # ------------------------------------------------------------------

    def _rule_based_advise(
        self,
        profile: StructuredProfile,
        top: List[SchemeResult],
        others: List[SchemeResult],
        warnings: List[str],
    ) -> RecommendationResponse:
        """
        Deterministic advisory generation – no LLM required.
        Produces sensible (though less personalised) responses.
        """
        def make_advice(scheme: SchemeResult) -> SchemeAdvice:
            reasons = []
            if profile.category:
                reasons.append(f"You are registered as a {profile.category}")
            if profile.income is not None:
                reasons.append(f"your annual income (₹{profile.income:,}) is within the eligibility limit")
            if profile.age is not None:
                reasons.append(f"your age ({profile.age}) falls within the required range")
            reason = " and ".join(reasons) + "." if reasons else "You meet the basic eligibility criteria."

            return SchemeAdvice(
                name=scheme.name,
                benefits=scheme.benefits,
                reason=reason.capitalize(),
                next_steps=[
                    f"Visit the official portal: {scheme.apply_link}",
                    "Gather required documents: Aadhaar card, income certificate, bank passbook",
                    "Contact your nearest Common Service Centre (CSC) for application support",
                ],
                apply_link=scheme.apply_link,
            )

        cat  = profile.category or "the identified category"
        inc  = f"₹{profile.income:,}" if profile.income else "your income range"
        reasoning = (
            f"Based on your profile as a {cat} with an annual income of {inc}, "
            f"we found {len(top) + len(others)} eligible scheme(s). "
            f"The top {len(top)} scheme(s) are the strongest matches."
        )

        return RecommendationResponse(
            top_schemes=[make_advice(s) for s in top],
            other_schemes=[make_advice(s) for s in others],
            reasoning=reasoning,
            next_steps=[
                "Keep digital copies of your Aadhaar, income certificate, and bank passbook ready",
                "Visit your nearest Common Service Centre (CSC) for free application assistance",
                "Check the official scheme portals for updated eligibility criteria",
            ],
            warnings=warnings,
        )

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    @staticmethod
    def _format_schemes_for_prompt(schemes: List[SchemeResult]) -> str:
        if not schemes:
            return "None"
        lines = []
        for i, s in enumerate(schemes, 1):
            lines.append(
                f"{i}. {s.name}\n"
                f"   Benefits: {s.benefits}\n"
                f"   Description: {s.description}\n"
                f"   Apply: {s.apply_link}\n"
                f"   Score: {s.score}"
            )
        return "\n".join(lines)

    @staticmethod
    def _build_warnings(profile: StructuredProfile, total_found: int) -> List[str]:
        warnings = []
        if profile.missing_fields:
            warnings.append(
                f"Profile is incomplete. Missing: {', '.join(profile.missing_fields)}. "
                "Providing these may surface additional schemes."
            )
        if total_found == 0:
            warnings.append("No eligible schemes found. Try broadening your category or checking income limits.")
        return warnings
