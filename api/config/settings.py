"""
config/settings.py
------------------
Central configuration for the AI Civic Assistant.
All environment variables and constants are managed here.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# LLM Provider – swap here to change provider globally
# ---------------------------------------------------------------------------
LLM_PROVIDER  = os.getenv("LLM_PROVIDER", "groq")      # "groq" | "nvidia" | "openai" | "mock"

# Groq – FREE tier, fast, no credit card needed → https://console.groq.com
GROQ_API_KEY  = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL    = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")   # free & fast

# NVIDIA NIM (optional)
NVIDIA_MODEL   = os.getenv("NVIDIA_MODEL",  "meta/llama-3.1-70b-instruct")
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")

# OpenAI (optional)
OPENAI_MODEL   = os.getenv("OPENAI_MODEL",  "gpt-4o-mini")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# ---------------------------------------------------------------------------
# Data paths
# ---------------------------------------------------------------------------
BASE_DIR    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEMES_FILE = os.path.join(BASE_DIR, "data", "schemes.json")

# ---------------------------------------------------------------------------
# Agent behaviour
# ---------------------------------------------------------------------------
MAX_TOP_SCHEMES   = 3   # How many schemes appear in "top_schemes"
MAX_OTHER_SCHEMES = 5   # How many appear in "other_schemes"
LLM_TEMPERATURE   = 0.3
LLM_MAX_TOKENS    = 1024
