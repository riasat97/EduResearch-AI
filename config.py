"""COMP 248 Team 7 — configuration for Prototype 2.a–2.d."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

# Prototype 2.b — one shared ChromaDB knowledge base.
DATABASE_PATH = ROOT / "chroma_db"
COLLECTION_NAME = "eduresearch_grade6_math"

# Design 1.a.2.b — authoritative Ontario Ministry of Education curriculum source.
# The ministry website renders the detailed expectations with JavaScript, so
# the prototype indexes the official PDF locally for a reproducible data source.
SOURCE_OVERVIEW_URL = (
    "https://www.dcp.edu.gov.on.ca/en/curriculum/"
    "elementary-mathematics/grades/g6-math/strands"
)
SOURCE_URL = (
    "https://assets-us-01.kc-usercontent.com/"
    "fbd574c4-da36-0066-a0c5-849ffb2de96e/"
    "90439c6e-f40c-4b58-840c-557ed88a9345/"
    "The%20Ontario%20Curriculum%20Grades%201%E2%80%938%20-%20"
    "Mathematics%2C%202020%20%28January%202021%29.pdf"
)
CURRICULUM_PDF_PATH = ROOT / "data" / "ontario_math_grades_1_to_8_2020.pdf"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# Prototype 2.a — CrewAI LLM configuration (Groq provider prefix is added below).
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()


def crewai_model_name() -> str:
    """Use CrewAI's provider-prefixed Groq model ID."""
    return GROQ_MODEL if GROQ_MODEL.startswith("groq/") else f"groq/{GROQ_MODEL}"


def require_api_key() -> None:
    """Validate secrets without displaying their values."""
    if not GROQ_API_KEY:
        raise RuntimeError("Missing GROQ_API_KEY in private .env configuration.")
