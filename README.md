# EduResearch AI

**COMP 248 — AI Systems Design | Team 7**  
**Project:** Multi-Agent Educational Research and Summarization Assistant  
**Domain:** School-level education — Ontario Grade 6 Mathematics  
**Status (December 3, 2026):** Working two-agent prototype; remaining design documentation and broader evaluation are in progress.

## 1. Project overview

EduResearch AI helps users research Ontario Grade 6 mathematics expectations using the **official Ontario Ministry of Education curriculum**. Instead of answering only from a language model's general knowledge, the application searches a local curriculum knowledge base, produces an answer with source references, and uses a separate reflective agent to review the answer before displaying it.

The prototype demonstrates **Retrieval-Augmented Generation (RAG)**, CrewAI agents and tool use, LangGraph orchestration, ChromaDB retrieval, reflection, and a Streamlit interface.

### Scope: designed system versus implemented prototype

| Agent | Planned responsibility | Current status |
| --- | --- | --- |
| **Planner / Router** | Analyze requests and delegate tasks to workers | **Design only** — not an independent running agent |
| **Research Worker** | Use a RAG tool to retrieve curriculum passages and draft a cited response | **Implemented and tested end-to-end** |
| **Summarization Worker** | Turn research findings into a structured educational summary | **Design only** — summarization currently happens within Research Worker |
| **Reflection Worker** | Evaluate evidence support, relevance, and completeness; recommend revision if needed | **Implemented and tested end-to-end** |

The intended architecture has **two levels: one Planner and three Workers**. The assignment's limited working prototype demonstrates the **Research Worker with a tool** and the **Reflection Worker**; it does not claim that all four agents have been deployed.

## 2. How the working system operates

```text
User question (Streamlit)
         |
         v
LangGraph workflow
         |
         v
Research Worker (CrewAI + Groq)
         |
         +--> search_grade6_curriculum tool
                 |
                 +--> SentenceTransformer embeddings + ChromaDB
                 |        (top 3 curriculum chunks)
                 +--> Official Grade 6 source passages [S1], [S2], [S3]
         |
         v
Grounded draft with citations
         |
         v
Reflection Worker (CrewAI + Groq)
         |
         +--> Scores source support, relevance, completeness (0–2 each)
         +--> Checks citation IDs and whether the RAG tool was called
         |
         +--> Fast mode: display result and flag any failed review
         |
         +--> Thorough mode: if failed, retry Research + Reflection once
         |
         v
Final response + source excerpts + review + elapsed time
```

**RAG preparation:** official curriculum PDF → extract Grade 6 section → split into overlapping passages → create MiniLM embeddings → store in persistent ChromaDB. A normal user query searches the **existing** index; it does not rebuild it.

## 3. Technology stack

| Technology | Purpose |
| --- | --- |
| Python 3.12 | Application language and tested Conda environment |
| CrewAI | Research and Reflection agents, tasks, and RAG tool invocation |
| Groq-hosted LLM | Draft answers and review generated responses |
| LangGraph | Shared workflow state, agent ordering, and conditional retry |
| LangChain text splitters | Chunk official curriculum text for indexing |
| ChromaDB | Persistent local vector knowledge base |
| Sentence Transformers (`all-MiniLM-L6-v2`) | Text embeddings for semantic retrieval |
| Streamlit | Browser-based chat UI, citation panels, review results, and timers |
| PyPDF | Extract relevant pages from the official PDF |
| Pytest | Offline automated tests |

## 4. Installation — Windows / VS Code

Open a terminal **in the `EduResearch_AI` project folder**, then create and activate the isolated environment:

```powershell
conda create -n eduresearch-248 python=3.12 -y
conda activate eduresearch-248
python -m pip install -r requirements.txt
python -m pip check
```

**Configure Groq (once):**

```powershell
Copy-Item .env.example .env
```

Open `.env` and set your **own** Groq API key:

```dotenv
GROQ_API_KEY=YOUR_OWN_GROQ_API_KEY
GROQ_MODEL=openai/gpt-oss-20b
```

The model ID is configurable. Use a model available in your Groq account. CrewAI adds the `groq/` provider prefix in application code. **Never share, commit, or submit the populated `.env` file.**

## 5. Official source and first-time indexing

The official source is **The Ontario Curriculum, Grades 1–8: Mathematics (2020)**. The loader reads the Grade 6 section from a local PDF to avoid relying on a JavaScript-rendered curriculum webpage.

1. Download the [official Ontario mathematics curriculum PDF](https://assets-us-01.kc-usercontent.com/fbd574c4-da36-0066-a0c5-849ffb2de96e/90439c6e-f40c-4b58-840c-557ed88a9345/The%20Ontario%20Curriculum%20Grades%201%E2%80%938%20-%20Mathematics%2C%202020%20%28January%202021%29.pdf).
2. Save it as **`data/ontario_math_grades_1_to_8_2020.pdf`** (exact filename).
3. From the project root, run:

```powershell
python main.py --index
```

**Observed indexing result:**

```text
Source: Ontario Mathematics 2020 (Grade 6 only)
PDF pages selected: 326–384
Extracted characters: 102374
Created curriculum chunks: 137
ChromaDB indexed document count: 137
```

The index is persisted in `chroma_db/` and can be reused across sessions. **Run `--index` only for initial setup or when you intentionally need to rebuild the collection**; it replaces the existing curriculum index.

## 6. Run the application

### Option A — Streamlit web interface (recommended)

```powershell
conda activate eduresearch-248
python -m streamlit run app.py
```

Open **http://localhost:8501**. The sidebar should report **“Knowledge base ready”** and the number of indexed chunks.

Example questions:

- `Summarize the Grade 6 expectations for algebra.`
- `What does the Grade 6 mathematics curriculum say about fractions?`
- `What are the Grade 6 mathematics expectations related to data literacy?`
- `What is the capital of Japan?` *(out-of-scope check)*

The interface displays the answer, cited curriculum excerpts, a review decision and score, an expandable execution trace, and **“Completed in ...”** elapsed time below each finished response. The timer shows the **measured time after completion**, not a live countdown.

### Review modes in the Streamlit sidebar

| Mode | What happens | Best use |
| --- | --- | --- |
| **Fast — one review** *(default)* | One Research run and one Reflection run. A failed review is flagged; no automatic retry. | Normal questions and responsive live demos |
| **Thorough — automatic revision** | The Reflection Worker can request one extra Research + Reflection cycle when the first review fails (maximum two research attempts). | Demonstrating feedback and adaptation |

**Both modes always run the Research Worker and Reflection Worker.** The choice controls only whether a full revision cycle can occur.

### Option B — command-line demonstration

```powershell
python main.py --ask "What does the Grade 6 curriculum expect students to understand about fractions?"
```

The CLI prints the generated answer, review metrics, RAG tool-use status, attempt count, and source references. **The CLI currently uses the workflow's default retry policy (up to two attempts); the Fast/Thorough selector is in Streamlit.**

Stop Streamlit with `Ctrl + C` in the terminal.

## 7. Reflection scoring and citation validation

The Reflection Worker evaluates:

| Criterion | Score range | Meaning |
| --- | --- | --- |
| Source support | 0–2 | How well the answer matches the retrieved passages |
| Relevance | 0–2 | How directly it answers the question |
| Completeness | 0–2 | Whether it covers the requested information |
| **Total** | **0–6** | Combined review score |

The current program marks a review as passed only when **all** of the following hold:

- The total score is at least **5/6**.
- The Research Worker made at least one RAG tool call.
- Citation IDs refer to retrieved evidence (such as `[S1]`, `[S2]`) **or** the program detects an unsupported-answer abstention without fabricated citations.

The validator accepts ASCII `[S1]` and supported Unicode bracket variants. **Citation-ID validity only checks that IDs correspond to retrieved passages; it does not independently establish that each factual claim is true.** Likewise, a 6/6 model-generated review score is not a verified accuracy measurement.

## 8. Performance observations

Terminal logs identify the time spent in RAG retrieval, Research Worker, Reflection Worker, and the full response. The Streamlit chat also records an elapsed time per answer.

**Recorded local runs (December 3, 2026):**

| Stage of development | Measured end-to-end / combined time | Notes |
| --- | ---: | --- |
| Initial agent execution | 109.2 s | Research 96.0 s; Reflection 13.2 s (combined agent time) |
| Timed run with automatic revision | 85.3 s | Two Research + Reflection cycles |
| Optimized Fast-mode run | **26.0 s** | Research 21.4 s; Reflection 1.4 s; approximately 10.7 s first RAG retrieval |

These observations are **individual runs under different configurations**, not a controlled performance benchmark. Groq latency, model availability, cold-start embedding load, and agent tool calls can change response times. The latest observed result is **26 seconds**, not a guaranteed response time. Repeated queries should be tested to report a meaningful average.

## 9. Verification and test plan

**Offline checks:**

```powershell
python -m pytest -q
python -m pip check
```

The consolidated current patch set passed **19 offline tests** (December 3, 2026). These test parsing, PDF extraction controls, reflection and citation validation, elapsed-time formatting, and review-mode routing. Offline tests do **not** replace a live Groq/Streamlit integration demonstration.

**Manual end-to-end checks:**

1. **Index status:** Confirm the sidebar shows 137 chunks after initial indexing.
2. **Grounded question:** Ask about fractions or algebra; inspect the retrieved chunks and citation IDs.
3. **Out-of-scope question:** Ask about an unrelated topic; verify it does not invent a curriculum answer.
4. **Reflection:** Confirm the score, feedback, `RAG tool called` flag, citation matching and attempt count.
5. **Review modes:** Compare Fast mode (one cycle) with Thorough mode (optional single revision).
6. **Timing:** Record three or more response times before reporting average performance.

For an academic report, save **actual** screenshots and terminal outputs. Do not report unexecuted scenarios as passed.

## 10. Project structure

```text
EduResearch_AI/
├── app.py                         # Streamlit chat, modes, citations, review, elapsed time
├── main.py                        # --index and --ask CLI commands
├── config.py                      # Paths, collection, model and API-key configuration
├── .env.example                   # Key names only; copy privately to .env
├── .streamlit/config.toml         # Light UI theme
├── requirements.txt
├── README.md
├── agents/
│   ├── research_worker.py         # CrewAI Research Agent + search tool and timings
│   └── reflection_worker.py       # CrewAI Reflection Agent
├── knowledge/
│   ├── source_loader.py           # Official PDF / Grade 6 extraction
│   └── vector_store.py           # Embeddings, indexing, top-3 retrieval
├── orchestration/
│   └── workflow.py                # LangGraph state and Fast/Thorough routing
├── evaluation/
│   └── metrics.py                 # Reflection scores, citation checks, pass conditions
├── utils/
│   └── performance.py             # Human-readable elapsed-time formatting
├── tests/                         # Automated offline tests
├── data/
│   ├── ontario_math_grades_1_to_8_2020.pdf  # Download separately
│   └── curriculum_snapshot.txt    # Generated by indexing
├── chroma_db/                     # Generated persistent index
├── diagrams/                      # Architecture draft; final UML still required
└── docs/                          # Plans, testing notes, meeting register, evidence guidance
```

`data/ontario_math_grades_1_to_8_2020.pdf`, `data/curriculum_snapshot.txt`, and `chroma_db/` may not exist in a fresh source-code copy until source setup/indexing is performed. The private `.env` must never be included in a public repository or submission archive.

## 11. COMP 248 assignment mapping

| Requirement | Implemented component / documentation | Status |
| --- | --- | --- |
| **Design 1.a.1** — Multi-agent architecture, roles, tools and workflows | Four-agent two-tier design in `docs/PROJECT_PLAN.md`; two working CrewAI agents | Design needs final individual workflows |
| **Design 1.a.2** — Naïve RAG, source and evaluation measures | `knowledge/`, official Ontario Mathematics PDF; planned retrieval metrics | Working RAG; quantitative retrieval evaluation pending |
| **Design 1.a.3** — Reflective capability, workflow and measures | `agents/reflection_worker.py`, `evaluation/metrics.py`, conditional LangGraph route | Working; final diagram/evaluation pending |
| **Design 1.b** — Main knowledge base and data model | ChromaDB records with content, IDs, embeddings and source metadata | Implemented; report description to finalize |
| **Design 1.c** — UML diagrams | `diagrams/` | Final component and sequence diagrams pending |
| **Design 1.d** — Responsible AI | Source attribution, out-of-scope handling and privacy/fairness discussion | Analysis and report pending |
| **Prototype 2.a** — CrewAI, LangChain and LangGraph | `agents/`, `orchestration/`, text splitter | Implemented |
| **Prototype 2.b** — ChromaDB RAG | `knowledge/vector_store.py` | Implemented; 137 chunks observed |
| **Prototype 2.c** — Streamlit | `app.py` | Implemented and exercised locally |
| **Prototype 2.d** — Tool-using agent and reflective agent | `agents/research_worker.py`, `agents/reflection_worker.py` | Implemented and exercised locally |

## 12. Remaining deliverables

- Confirm answer quality and document a small, **labeled** retrieval test set before claiming Precision@3, Recall@3, MRR or groundedness values.
- Finalize four **individual agent workflow diagrams**, UML component diagram and UML sequence diagram; clearly label design-only components.
- Complete the analysis report in the professor's assignment order (Design 1.a–1.d; Prototype 2.a–2.d), with real screenshots, assumptions, references and meeting log.
- Prepare the team presentation (maximum eight slides) and final submission ZIP per the assignment instructions.
- Update any older `docs/` files that still refer to the early, unverified starter state.

## 13. Troubleshooting

| Symptom | Check / action |
| --- | --- |
| `Missing GROQ_API_KEY` | Confirm `.env` exists at the project root and contains your private key. |
| `Knowledge index not found` | Download the curriculum PDF and run `python main.py --index` once. |
| Streamlit shows **Connecting** | Confirm the terminal server is still running; refresh `http://localhost:8501`. |
| First question is slower | The embedding model may initialize on the first retrieval; subsequent calls can be much faster. |
| Reflection fails / citations invalid | Expand **Reflection details and execution trace**, check sources and retry in Thorough mode if appropriate. |
| Groq or CrewAI request fails | Check network, key, model availability, rate limits and terminal error output. |

## 14. References

- Ontario Ministry of Education. *The Ontario Curriculum, Grades 1–8: Mathematics* (2020). [Official PDF](https://assets-us-01.kc-usercontent.com/fbd574c4-da36-0066-a0c5-849ffb2de96e/90439c6e-f40c-4b58-840c-557ed88a9345/The%20Ontario%20Curriculum%20Grades%201%E2%80%938%20-%20Mathematics%2C%202020%20%28January%202021%29.pdf).
- Ontario Ministry of Education. [Grade 6 Mathematics curriculum overview](https://www.dcp.edu.gov.on.ca/en/curriculum/elementary-mathematics/grades/g6-math/strands).
- [CrewAI documentation](https://docs.crewai.com/).
- [LangGraph documentation](https://docs.langchain.com/oss/python/langgraph/overview).
- [Chroma documentation](https://docs.trychroma.com/).
- [Streamlit documentation](https://docs.streamlit.io/).
- COMP 248 — AI Systems Design, Professor Mayy Habayeb, project assignment and class labs (Weeks 8–11).
