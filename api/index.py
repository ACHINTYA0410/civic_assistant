"""
app.py – FastAPI entry point. Groq FREE tier LLM by default.
"""

import logging, os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from models.schemas import UserProfile, RecommendationResponse
from agents.planner   import PlannerAgent
from agents.retriever import RetrieverAgent
from agents.advisor   import AdvisorAgent
from config.settings  import (LLM_PROVIDER, GROQ_API_KEY, GROQ_MODEL,
                               NVIDIA_MODEL, NVIDIA_API_KEY, OPENAI_MODEL)

load_dotenv()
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


agents: dict = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    llm = _build_llm()
    agents["planner"]   = PlannerAgent(llm=llm)
    agents["retriever"] = RetrieverAgent(llm=llm)
    agents["advisor"]   = AdvisorAgent(llm=llm)
    logger.info("All agents initialised and ready.")
    yield
    agents.clear()


app = FastAPI(
    title="AI Civic Assistant",
    description="Multi-agent system for Indian government scheme recommendations.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "ok", "llm_provider": LLM_PROVIDER}


@app.post("/recommend", response_model=RecommendationResponse, tags=["Schemes"])
def recommend(user: UserProfile) -> RecommendationResponse:
    """
    Pipeline: Planner → Retriever → Advisor

    Minimal body: `{ "age": 22, "income": 250000, "category": "student" }`
    """
    try:
        profile   = agents["planner"].plan(user)
        retrieval = agents["retriever"].retrieve(profile)
        return      agents["advisor"].advise(profile, retrieval)
    except Exception as e:
        logger.exception(e)
        raise HTTPException(status_code=500, detail=str(e))
