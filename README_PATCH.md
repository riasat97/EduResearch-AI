# EduResearch AI — Fast vs. Thorough Review update

## Objective
Reduce latency caused by unnecessary full Research + Reflection retries. This update **does not remove the Research Agent, CrewAI RAG tool, Reflection Agent, or LangGraph orchestration**.

## Files changed
- `app.py`: Adds an explicit **Review mode** selection in the sidebar and shows that mode in the elapsed-time caption.
- `orchestration/workflow.py`: Adds a tested routing decision for either one or two complete Research + Reflection cycles.
- `tests/test_review_modes.py`: Offline tests for both modes.

## Modes
- **Fast — one review (default):** Runs Research + Reflection exactly once. If the review fails, the UI flags that the answer needs verification rather than silently declaring success. Saves time by avoiding another full Research + Reflection pass.
- **Thorough — automatic revision:** Preserves the original behavior: when the review fails, repeat Research + Reflection one more time, with reviewer feedback, subject to a maximum of two attempts.

The professor's required agent-with-tool and reflective-agent prototype remains available in both modes. The thorough mode demonstrates the LangGraph feedback loop.

## Installation
1. Stop Streamlit with `Ctrl + C`.
2. Extract the ZIP into the current `EduResearch_AI` folder, replacing matching files. Keep `.env`, `chroma_db`, and `data` unchanged.
3. Run `python -m pytest -q`.
4. Start `python -m streamlit run app.py`.
5. Test one query in Fast mode, then optionally in Thorough mode. Compare the displayed execution times and review status.

## Limitations
- No guarantee of a specific speed. CrewAI and Groq latency still vary.
- Fast mode may return an answer flagged as unapproved; if this happens, verify sources or use Thorough mode.
- Retrieving a curriculum passage is not independent proof that every generated statement is true.
- The first ChromaDB retrieval after a cold start can still incur embedding-model initialization.
