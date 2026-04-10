"""
agents/planner.py
-----------------
PLANNER AGENT – "Understand and Organise"

Responsibilities:
  1. Accept the raw user input (UserProfile)
  2. Detect missing or ambiguous fields
  3. Produce a normalised StructuredProfile for downstream agents
  4. Optionally use the LLM to infer category when it is absent

The Planner does NOT call any scheme tools or generate advice. Its sole
job is input understanding and profile structuring.
"""

import logging
from typing import List

from models.schemas import UserProfile, StructuredProfile
from config.settings import LLM_PROVIDER

logger = logging.getLogger(__name__)

# Fields required for high-quality recommendations
CRITICAL_FIELDS = ["age", "income", "category"]
OPTIONAL_FIELDS = ["state", "gender", "name"]

# Mapping of common synonyms → canonical categories
CATEGORY_ALIASES = {
    "farming":      "farmer",
    "agriculture":  "farmer",
    "agri":         "farmer",
    "study":        "student",
    "studying":     "student",
    "college":      "student",
    "school":       "student",
    "poor":         "bpl",
    "below poverty": "bpl",
    "bpl":          "bpl",
    "business":     "self_employed",
    "entrepreneur": "self_employed",
    "shop":         "self_employed",
    "vendor":       "self_employed",
    "freelance":    "self_employed",
    "old":          "senior",
    "elderly":      "senior",
    "pensioner":    "senior",
    "retired":      "senior",
    "parent":       "parent",
    "daughter":     "parent",
    "girl child":   "parent",
}

VALID_CATEGORIES = {"student", "farmer", "bpl", "self_employed", "senior", "parent"}


class PlannerAgent:
    """
    Stateless planner that converts raw UserProfile → StructuredProfile.
    Can optionally call the LLM for category inference (disabled by default
    to keep costs minimal and latency low).
    """

    def __init__(self, llm=None):
        """
        Args:
            llm: Optional LLM wrapper. If provided, used for category inference
                 when category is missing. Pass None to skip LLM calls.
        """
        self.llm = llm

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def plan(self, user: UserProfile) -> StructuredProfile:
        """
        Main method. Converts a UserProfile into a StructuredProfile.

        Steps:
          1. Normalise category (alias resolution + validation)
          2. Detect missing critical fields
          3. If category is missing and LLM is available, infer from context
          4. Return StructuredProfile with warnings attached
        """
        logger.info(f"[Planner] Processing profile for: {user.name or 'Anonymous'}")

        # Step 1: Normalise category
        category = self._normalise_category(user.category)

        # Step 2: Detect missing fields
        missing = self._detect_missing_fields(user, category)

        # Step 3: LLM-based category inference (only when category is absent)
        if category is None and self.llm is not None:
            category = self._infer_category_via_llm(user)
            if category:
                missing = [f for f in missing if f != "category"]

        profile_complete = len(missing) == 0

        profile = StructuredProfile(
            age=user.age,
            income=user.income,
            state=user.state,
            category=category,
            gender=user.gender,
            name=user.name,
            missing_fields=missing,
            profile_complete=profile_complete,
        )

        logger.info(
            f"[Planner] Profile built – complete={profile_complete}, "
            f"missing={missing}, category={category}"
        )
        return profile

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _normalise_category(self, raw: str | None) -> str | None:
        """Resolve aliases and validate the category string."""
        if raw is None:
            return None
        lower = raw.lower().strip()
        # Try alias map first
        resolved = CATEGORY_ALIASES.get(lower, lower)
        if resolved in VALID_CATEGORIES:
            return resolved
        # Partial match fallback
        for valid in VALID_CATEGORIES:
            if valid in lower:
                return valid
        logger.warning(f"[Planner] Unrecognised category '{raw}' – treating as None")
        return None

    def _detect_missing_fields(self, user: UserProfile, resolved_category: str | None) -> List[str]:
        """Return list of critical field names that are absent."""
        missing = []
        if user.age is None:
            missing.append("age")
        if user.income is None:
            missing.append("income")
        if resolved_category is None:
            missing.append("category")
        return missing

    def _infer_category_via_llm(self, user: UserProfile) -> str | None:
        """
        Ask the LLM to guess the category from whatever context exists.
        Returns a canonical category string or None.
        """
        context = (
            f"Age: {user.age}, State: {user.state}, "
            f"Gender: {user.gender}, Name: {user.name}"
        )
        prompt = (
            f"Given this partial user profile: {context}\n"
            f"Which ONE of these categories best describes the user?\n"
            f"Options: {', '.join(VALID_CATEGORIES)}\n"
            f"Reply with ONLY the category word, nothing else."
        )
        try:
            raw = self.llm.invoke(prompt).content.strip().lower()
            return raw if raw in VALID_CATEGORIES else None
        except Exception as e:
            logger.warning(f"[Planner] LLM inference failed: {e}")
            return None
