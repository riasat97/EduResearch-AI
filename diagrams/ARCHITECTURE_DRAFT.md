# Draft only — not a finalized assignment architecture

The complete design contains 4 agents; the first prototype runs only the Research and Reflection workers.

```mermaid
flowchart TD
  A[Research Analyst] --> UI[Streamlit UI]
  UI --> P[Agent 1: Planner / Router\nDesign only]
  P --> R[Agent 2: Research Worker\nPrototype]
  R <-->|Search tool| KB[(ChromaDB\nOfficial Grade 6 B1)]
  R --> S[Agent 3: Summarization Worker\nDesign only]
  S --> F[Agent 4: Reflection Worker\nPrototype]
  F -->|Passed| O[Final cited summary]
  F -->|Revision, max once| R
```

**Implemented prototype route:** Streamlit → Research Worker + ChromaDB → Reflection Worker → final answer or one revision. The planner and summarizer are designed for the full architecture and not claimed as implemented.
