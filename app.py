"""COMP 248 Team 7 — Prototype 2.c: Streamlit educational research workspace.

Week 10 Lab 2: st.chat_input, st.chat_message and st.session_state.
"""
from __future__ import annotations

import re
from typing import Any
from time import perf_counter

from utils.performance import format_elapsed

import streamlit as st

from config import COLLECTION_NAME, DATABASE_PATH, SOURCE_OVERVIEW_URL

# ============================================================================
# PROTOTYPE 2.c.1 — CONFIGURE THE STREAMLIT FRONTEND
# ============================================================================
st.set_page_config(
    page_title="EduResearch AI | Grade 6 Mathematics",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="expanded",
)

# CSS only affects presentation; all answers and evidence are displayed through
# Streamlit's own widgets to avoid rendering untrusted model output as HTML.
st.markdown(
    """
    <style>
    .block-container {max-width: 1320px; padding-top: 2.1rem; padding-bottom: 5rem;}
    [data-testid="stSidebar"] {background: #f5f8fc; border-right: 1px solid #e2eaf5;}
    [data-testid="stSidebar"] .block-container {padding-top: 2rem;}
    .hero {background: linear-gradient(120deg, #17365f 0%, #245789 75%, #2b739b 100%);
           border-radius: 20px; padding: 28px 32px; color: white; margin-bottom: 19px;}
    .hero .eyebrow {font-size: .74rem; font-weight: 750; letter-spacing: .12em;
                   color: #bce9f5; margin-bottom: 12px;}
    .hero h1 {color: white !important; font-size: 2.25rem; font-weight: 750;
              margin: 0 0 10px 0; line-height: 1.15;}
    .hero .sub {color: #e0eef9; font-size: 1.03rem; line-height: 1.5;
                max-width: 800px; margin: 0;}
    .softlabel {font-size: .78rem; letter-spacing: .055em; font-weight: 700;
                color: #52708c; text-transform: uppercase; margin-bottom: 8px;}
    .callout {background: #f1f6fc; color: #213d60; padding: 13px 16px;
              border-radius: 12px; border: 1px solid #dae7f7; font-size: .93rem;}
    [data-testid="stChatMessage"] {background: #ffffff; border: 1px solid #e1eaf5;
              padding: 15px 16px; border-radius: 16px; margin: 8px 0 12px;}
    [data-testid="stChatMessage"] p {font-size: 1rem; line-height: 1.62;}
    div.stButton > button {border-radius: 11px; min-height: 2.65rem;
              font-weight: 600;}
    div[data-testid="stMetric"] {background: #f7faff; border: 1px solid #e3ebf5;
              padding: 12px 14px; border-radius: 13px;}
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {font-size: 1.45rem;}
    [data-testid="stChatInput"] textarea {font-size: 1.02rem;}
    .section-title {font-size: 1.18rem; color: #16385d; font-weight: 750;
                    margin: 18px 0 8px;}
    @media(max-width: 850px) {
       .hero {padding: 20px;}
       .hero h1 {font-size: 1.72rem;}
       .block-container {padding-top: 1.25rem;}
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================================
# PROTOTYPE 2.c.2 — READ INDEX STATUS WITHOUT REINDEXING
# ============================================================================
@st.cache_data(ttl=60, show_spinner=False)
def get_index_count() -> int | None:
    """Read the existing Chroma collection count; never create an index in the UI."""
    try:
        import chromadb

        client = chromadb.PersistentClient(path=str(DATABASE_PATH))
        collection = client.get_collection(name=COLLECTION_NAME)
        return int(collection.count())
    except Exception:
        return None


def display_review(
    review: dict[str, Any], *, tool_called: bool, attempts: int,
    research_seconds: float = 0.0, reflection_seconds: float = 0.0,
    retrieval_seconds: float = 0.0, tool_calls: int = 0,
) -> None:
    """Design 1.a.3 — Show the actual reflector's metrics and review decision."""
    passed = bool(review.get("passed", False))
    abstained = bool(review.get("abstained", False))
    total = int(review.get("total", 0))

    if not review.get("citations_valid", False):
        st.warning(f"**Citation verification failed** · {total}/6 · Check references and source matching")
    elif passed and abstained:
        st.info(f"**Review passed** · {total}/6 · The retrieved material did not support an answer.")
    elif passed:
        st.success(f"**Reflection review passed** · {total}/6")
    else:
        st.warning(f"**Review requires verification** · {total}/6")

    with st.expander("Reflection details and execution trace", expanded=False):
        scores = st.columns(3, gap="small")
        for col, label, key in zip(
            scores,
            ("Source support", "Relevance", "Completeness"),
            ("source_support", "relevance", "completeness"),
        ):
            with col:
                st.metric(label, f"{review.get(key, 0)}/2")
        st.write("**Review feedback:**", review.get("feedback", "No feedback returned."))
        st.caption(
            f"RAG tool called: {'Yes' if tool_called else 'No'}"
            f"  •  Agent attempts: {attempts}"
            f"  •  Citation IDs match sources: {'N/A' if abstained else 'Yes' if review.get('citations_valid') else 'No'}"
        )
        if research_seconds or reflection_seconds:
            st.markdown("**Execution timings (all attempts)**")
            st.caption(
                f"Research: {format_elapsed(research_seconds)}"
                f"  •  Reflection: {format_elapsed(reflection_seconds)}"
                f"  •  ChromaDB retrieval: {format_elapsed(retrieval_seconds)}"
                f"  •  Tool calls: {tool_calls}"
            )
        st.caption("Automated review scores are quality indicators, not independent proof of correctness.")


def display_evidence(evidence: list[dict[str, Any]]) -> None:
    """Design 1.a.2 — Show retrieved source chunks and their original URLs."""
    with st.expander(f"Sources consulted ({len(evidence)})", expanded=False):
        for item in evidence:
            ref = str(item.get("reference", "Source"))
            chunk = item.get("chunk_index", "—")
            st.markdown(f"**[{ref}] Ontario Grade 6 Mathematics · Chunk {chunk}**")
            source_url = item.get("source_url")
            if isinstance(source_url, str) and source_url.startswith(("http://", "https://")):
                st.link_button("Open official curriculum PDF", source_url)
            text = str(item.get("text", "")).strip()
            if text:
                st.caption(text[:460] + ("…" if len(text) > 460 else ""))
            st.divider()


def display_assistant_turn(turn: dict[str, Any]) -> None:
    """Re-render complete answers, metrics and sources after Streamlit reruns."""
    with st.chat_message("assistant", avatar="📘"):
        st.markdown(turn.get("content") or "No supported answer available.")
        # Display measured, completed processing time beneath each response.
        if "elapsed_seconds" in turn:
            mode_note = f"  ·  {turn['review_mode']}" if turn.get("review_mode") else ""
            st.caption(f"⏱️ Completed in {format_elapsed(turn['elapsed_seconds'])}{mode_note}")
        if "review" in turn:
            display_review(
                turn.get("review") or {},
                tool_called=bool(turn.get("tool_called", False)),
                attempts=int(turn.get("attempts", 0)),
                research_seconds=float(turn.get("research_seconds", 0.0)),
                reflection_seconds=float(turn.get("reflection_seconds", 0.0)),
                retrieval_seconds=float(turn.get("retrieval_seconds", 0.0)),
                tool_calls=int(turn.get("tool_calls", 0)),
            )
        if turn.get("evidence"):
            display_evidence(turn["evidence"])


# ============================================================================
# PROTOTYPE 2.c.3 — MANAGE THE SESSION STATE (WEEK 10 LAB 2)
# ============================================================================
if "messages" not in st.session_state:
    st.session_state.messages = []

index_count = get_index_count()

with st.sidebar:
    st.markdown("### 📘 EduResearch AI")
    st.caption("COMP 248 · Team 7 · Research workspace")
    st.divider()
    st.markdown("**Research scope**")
    st.write("Ontario Grade 6 Mathematics")
    if index_count is None:
        st.warning("Knowledge index not found")
        st.caption("Build it with `python main.py --index`.")
    else:
        st.success(f"Knowledge base ready · {index_count} chunks")

    st.markdown("**Agent workflow**")
    st.markdown("**1. Research** — Search curriculum through ChromaDB")
    st.markdown("**2. Reflect** — Check evidence, relevance and completeness")
    st.markdown("**3. Respond** — Return an answer and source references")
    st.divider()
    # A complete Research + Reflection review always runs in both modes.
    # Only the automatic second research/review cycle is optional.
    review_mode = st.radio(
        "Review mode",
        ["Fast — one review", "Thorough — automatic revision"],
        index=0, key="review_mode",
        help=("Fast performs one Research + Reflection cycle and flags any failed review. "
              "Thorough retries the full cycle once when review fails."),
    )
    max_attempts = 1 if review_mode.startswith("Fast") else 2
    st.caption("Both modes use CrewAI research tools and a Reflection Agent.")
    st.divider()
    st.link_button("Official Ontario curriculum", SOURCE_OVERVIEW_URL, use_container_width=True)
    if st.button("Clear conversation", key="clear_conversation", use_container_width=True, type="secondary"):
        st.session_state.messages = []
        st.rerun()
    st.caption("This is a curriculum-research prototype, not a substitute for the official document.")

# ============================================================================
# PROTOTYPE 2.c.4 — HEADER, RESEARCH WORKSPACE AND EXAMPLE PROMPTS
# ============================================================================
st.markdown(
    """
    <div class="hero">
      <div class="eyebrow">EDUCATION RESEARCH · ONTARIO CURRICULUM</div>
      <h1>Research Grade 6 mathematics with confidence.</h1>
      <p class="sub">Ask about curriculum expectations and explore an evidence-based
      answer, its cited source passages, and the AI review decision.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

summary_a, summary_b, summary_c = st.columns(3, gap="medium")
with summary_a:
    st.metric("Curriculum", "Grade 6 Mathematics")
with summary_b:
    st.metric("Indexed passages", str(index_count) if index_count is not None else "Not indexed")
with summary_c:
    st.metric("Active agents", "Research + Reflection")

main_col, info_col = st.columns([3.25, 1.2], gap="large")

selected_prompt: str | None = None
with main_col:
    st.markdown('<div class="section-title">Research conversation</div>', unsafe_allow_html=True)
    if not st.session_state.messages:
        st.markdown(
            '<div class="callout">Start with a question below, or choose an example. '
            'The Research Agent consults the official curriculum, and the Reflection Agent '
            'reviews the answer before you see it.</div>',
            unsafe_allow_html=True,
        )
        st.write("")
        st.markdown("**Suggested questions**")
        suggestions = [
            ("Fractions and decimals", "What does the Grade 6 mathematics curriculum say about fractions and decimals?"),
            ("Algebra expectations", "Summarize the Grade 6 expectations for algebra."),
            ("Data literacy", "What are the Grade 6 mathematics expectations related to data literacy?"),
        ]
        for col, (label, question) in zip(st.columns(3, gap="small"), suggestions):
            with col:
                if st.button(label, use_container_width=True):
                    selected_prompt = question
    else:
        for message in st.session_state.messages:
            if message["role"] == "user":
                with st.chat_message("user", avatar="👤"):
                    st.markdown(message["content"])
            else:
                display_assistant_turn(message)

with info_col:
    st.markdown('<div class="section-title">Research guide</div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("**How an answer is produced**")
        st.write("**01**  Retrieve relevant curriculum passages")
        st.write("**02**  Generate a grounded response")
        st.write("**03**  Review citations and completeness")
        st.write("**04**  Display results with evidence")
    with st.container(border=True):
        st.markdown("**What the score means**")
        st.write("The reviewer evaluates source support, relevance and completeness (0–2 each).")
        st.caption("Passing a score does not guarantee that every claim is correct.")
    st.caption("Source: Ontario Curriculum, Grades 1–8: Mathematics (2020), Grade 6 section.")

# The bottom chat input stays visible; suggestion buttons use the same workflow.
entered_prompt = st.chat_input(
    "Ask about Grade 6 mathematics…",
    disabled=index_count is None, key="question_input",
)
question = selected_prompt or entered_prompt

# ============================================================================
# PROTOTYPE 2.c.5 — EXECUTE CREWAI + LANGGRAPH AND DISPLAY REVIEW EVIDENCE
# ============================================================================
def question_with_context(question: str, messages: list[dict]) -> str:
    """2.c — Resolve explicit follow-ups with one prior user question only."""
    if not re.search(r"\b(explain (that|this|it)|elaborate on (that|this)|"
                     r"(give|show)( me)? (an|another) example)\b", question, re.I):
        return question
    for turn in reversed(messages):
        if turn["role"] == "user":
            topic = turn["content"][:400]
            return f"Previous user question (topic only, never evidence): {topic}\nCurrent question: {question}"
    return question


if question:
    research_question = question_with_context(question, st.session_state.messages)
    st.session_state.messages.append({"role": "user", "content": question})
    # Measure end-to-end time including all CrewAI/LangGraph calls, retries,
    # ChromaDB retrieval, and backend execution overhead.
    started = perf_counter()
    with st.spinner("Searching curriculum and reviewing source support…"):
        try:
            from orchestration.workflow import build_workflow

            result = build_workflow().invoke({
                "question": research_question,
                "attempts": 0,
                "feedback": "",
                "max_attempts": max_attempts,
            })
            elapsed_seconds = perf_counter() - started
            print(f"[Performance] Total response time: {elapsed_seconds:.1f}s", flush=True)
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": result.get("answer") or "No supported answer available.",
                    "review": result.get("review") or {},
                    "evidence": result.get("evidence") or [],
                    "tool_called": bool(result.get("tool_called", False)),
                    "attempts": int(result.get("attempts", 0)),
                    "elapsed_seconds": elapsed_seconds,
                    "research_seconds": float(result.get("research_seconds", 0.0)),
                    "reflection_seconds": float(result.get("reflection_seconds", 0.0)),
                    "retrieval_seconds": float(result.get("retrieval_seconds", 0.0)),
                    "tool_calls": int(result.get("tool_calls", 0)),
                    "review_mode": review_mode,
                }
            )
            st.rerun()
        except Exception as exc:
            st.error(
                f"Could not complete this request ({type(exc).__name__}). "
                "Check your index, dependencies and API configuration."
            )
            # Retain the question for retry but do not invent an assistant answer.
