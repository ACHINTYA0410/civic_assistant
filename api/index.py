import sys, os
from pathlib import Path

# Vercel Path Fix: Ensure the current directory (api/) is in the Python path
current_dir = Path(__file__).parent.absolute()
if str(current_dir) not in sys.path:
    sys.path.append(str(current_dir))

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from models.schemas import UserProfile, RecommendationResponse
from agents.planner   import PlannerAgent
from agents.retriever import RetrieverAgent
from agents.advisor   import AdvisorAgent
from config.settings  import (LLM_PROVIDER, GROQ_API_KEY, GROQ_MODEL,
                               NVIDIA_MODEL, NVIDIA_API_KEY, OPENAI_MODEL)

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger(__name__)


def _build_llm():
    """
    Return the configured LLM, or None for fully offline rule-based mode.

    FREE options:
      groq → https://console.groq.com  (free tier, fast Llama 3, no credit card)
      mock → fully offline, zero cost, zero setup
    """
    if LLM_PROVIDER == "groq":
        if not GROQ_API_KEY:
            logger.warning("GROQ_API_KEY not set – falling back to rule-based (mock) mode")
            return None
        try:
            from langchain_groq import ChatGroq
            llm = ChatGroq(model=GROQ_MODEL, groq_api_key=GROQ_API_KEY, temperature=0.3)
            logger.info(f"LLM: Groq FREE tier – {GROQ_MODEL}")
            return llm
        except ImportError:
            logger.warning("langchain-groq not installed. Run: pip install langchain-groq")
            return None

    elif LLM_PROVIDER == "nvidia":
        if not NVIDIA_API_KEY:
            logger.warning("NVIDIA_API_KEY not set – falling back to mock mode"); return None
        try:
            from langchain_nvidia_ai_endpoints import ChatNVIDIA
            return ChatNVIDIA(model=NVIDIA_MODEL, nvidia_api_key=NVIDIA_API_KEY)
        except ImportError:
            logger.warning("langchain-nvidia-ai-endpoints not installed"); return None

    elif LLM_PROVIDER == "openai":
        if not os.getenv("OPENAI_API_KEY"):
            logger.warning("OPENAI_API_KEY not set – falling back to mock mode"); return None
        try:
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(model=OPENAI_MODEL, temperature=0.3)
        except ImportError:
            logger.warning("langchain-openai not installed"); return None

    else:
        logger.info("LLM: mock mode – rule-based responses, no API key needed")
        return None


# Global agents cache
_agents_cache: dict = {}

def get_agents():
    """Lazy-load agents to avoid startup overhead on serverless platforms."""
    if not _agents_cache:
        try:
            llm = _build_llm()
            _agents_cache["planner"]   = PlannerAgent(llm=llm)
            _agents_cache["retriever"] = RetrieverAgent(llm=llm)
            _agents_cache["advisor"]   = AdvisorAgent(llm=llm)
            logger.info("Agents initialized successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize agents: {e}")
            raise HTTPException(status_code=500, detail="AI System Initialization Failed")
    return _agents_cache


app = FastAPI(
    title="AI Civic Assistant",
    description="Multi-agent system for Indian government scheme recommendations.",
    version="1.1.0",
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/health", tags=["System"])
@app.get("/api/health", tags=["System"])
def health_check():
    """Health check endpoint. Verified working at /api/health."""
    return {
        "status": "ok", 
        "llm_provider": LLM_PROVIDER,
        "env": "production" if os.getenv("VERCEL") else "development"
    }


@app.post("/recommend", response_model=RecommendationResponse, tags=["Schemes"])
@app.post("/api/recommend", response_model=RecommendationResponse, tags=["Schemes"])
def recommend(user: UserProfile) -> RecommendationResponse:
    """
    Main recommendation pipeline.
    """
    try:
        agents = get_agents()
        profile   = agents["planner"].plan(user)
        retrieval = agents["retriever"].retrieve(profile)
        return      agents["advisor"].advise(profile, retrieval)
    except Exception as e:
        logger.exception(f"Recommendation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


