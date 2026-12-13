# EduResearch AI

**COMP 248 — AI Systems Design | Team 7**  
**Project:** Multi-Agent Educational Research and Summarization Assistant  
**Domain:** School-level education — Ontario Grade 6 Mathematics  
**Status (December 13, 2026)** — Two working agents, a retrieval benchmark and a separate live workflow evaluation. See [project status](docs/PROJECT_STATUS.md) for measured results and limitations.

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
                 |        (top 3 curriculum chunks per search)
                 +--> Official Grade 6 passages with stable IDs [S1], [S2], …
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

1. If the supplied PDF is missing, download the [official Ontario mathematics curriculum PDF](https://assets-us-01.kc-usercontent.com/fbd574c4-da36-0066-a0c5-849ffb2de96e/90439c6e-f40c-4b58-840c-557ed88a9345/The%20Ontario%20Curriculum%20Grades%201%E2%80%938%20-%20Mathematics%2C%202020%20%28January%202021%29.pdf).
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

For explicit follow-ups such as “Can you explain that with an example?”, Streamlit supplies up to 400 characters of the last user question as topic context. The worker searches again. Previous answers do not supply evidence. Clear conversation removes this session history. Independent questions and CLI invocations start without prior context.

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

- The total reaches **5/6** and **source support is 2/2**. The reviewer checks each claim against its cited passage, checks whether the answer addresses the question, and checks whether it covers the requested parts.
- The final research attempt retrieves evidence through the CrewAI tool.
- An answer cites only IDs returned during that attempt, or gives the complete standalone response “The supplied curriculum does not contain the requested information.” The reviewer must judge the abstention justified.

Each attempt allows up to two tool searches. The first occurrence of a source passage gets the next ID. Subsequent searches reuse that ID for the same passage and retain earlier evidence. A revision starts a fresh set of IDs. The reviewer and interface receive the final attempt’s evidence. Tool counts and timings include all attempts.

The validator accepts ASCII and supported Unicode brackets. ID matching cannot establish whether a claim follows from a source. Both agents use the configured model, so review scores are automated quality signals. Human correctness judgments must be recorded separately.

## 8. Evaluation and performance

Run from the project root with the existing index.

```powershell
python -m evaluation.rag_eval
python -m evaluation.workflow_eval --mode both --pause 15
```

**1.a.2.a — Retrieval.** Shehara’s evaluator runs locally without Groq. It scores 12 in-scope and two ambiguous questions. Two unrelated questions contribute distances and latency only. Set `--k` between 1 and the collection size. The output is `evaluation/results/rag_eval_results.csv`.

Q02 targets B1.3 and Q03 targets B2.7, B2.8 and B2.11. Q04 and Q14 use manually checked phrases from PDF pages 338–339 and 372–374 for both the collection and the retrieved passages. These labels include relevant continuations and exclude incidental references. Most other labels still depend on literal codes and can miss context or credit cross-references. Recheck the labels after changing the PDF or chunking. No automatic distance threshold is applied.

On the existing 137 passages, Precision@3 was **0.500**, Recall@3 **0.504**, Hit Rate@3 **1.000** and MRR@3 **0.833**. Mean retrieval time was **0.034 s** over 16 queries after collection and model initialization. A hit means at least one labelled passage was retrieved. It does not establish answer correctness.

**1.a.3 / 2.d — Live workflow.** The second command uses the configured Groq account. The default sample is Q01, Q04, Q14, Q15 and Q16 in both modes, alternating which mode runs first. Use `--mode fast` or `--mode thorough` and `--ids Q01 Q15` for a smaller run. The optional pause spaces requests to reduce rate-limit pressure. It is excluded from elapsed time.

Each run writes a timestamped CSV under `evaluation/results/`. Check the row count and error column before using a run. Failed requests are excluded from averages and cause a nonzero exit. An interruption leaves completed rows on disk. Review the answer and the source-to-chunk mapping before filling in `human_correct`. Citation rates exclude abstentions, revision success counts only second attempts, and unrelated-question abstention is measured separately. A missing denominator is reported as N/A. Timing covers the graph invocation, including any provider retries and revision. Retrieval is part of research time. Initial collection setup and rendering are excluded. See [measured workflow results](docs/PROJECT_STATUS.md).

## 9. Verification and test plan

**Offline checks:**

```powershell
python -m pytest -q
python -m pip check
```

The merged baseline passed 23 tests. Additional regression tests cover repeated searches, evidence across attempts, review gates, benchmark labels, invalid k values and Streamlit follow-ups. See [project status](docs/PROJECT_STATUS.md) for the current test count.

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
│   ├── rag_eval.py                # Retrieval benchmark and CSV export
│   ├── workflow_eval.py           # Live paired workflow evaluation
│   └── metrics.py                 # Reflection scores, citation checks, pass conditions
├── utils/
│   └── performance.py             # Human-readable elapsed-time formatting
├── tests/                         # Automated offline tests
├── data/
│   ├── ontario_math_grades_1_to_8_2020.pdf  # Official source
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
| **Design 1.a.2** — Naïve RAG, source and evaluation measures | `knowledge/`, official Ontario Mathematics PDF, `evaluation/rag_eval.py` | Evaluated on 16 questions |
| **Design 1.a.3** — Reflective capability, workflow and measures | `agents/reflection_worker.py`, `evaluation/metrics.py`, conditional LangGraph route | Working with live workflow evaluation |
| **Design 1.b** — Main knowledge base and data model | ChromaDB records with content, IDs, embeddings and source metadata | Implemented; report description to finalize |
| **Design 1.c** — UML diagrams | `diagrams/` | Final component and sequence diagrams pending |
| **Design 1.d** — Responsible AI | Source attribution, out-of-scope handling and privacy/fairness discussion | Analysis and report pending |
| **Prototype 2.a** — CrewAI, LangChain and LangGraph | `agents/`, `orchestration/`, text splitter | Implemented |
| **Prototype 2.b** — ChromaDB RAG | `knowledge/vector_store.py` | Implemented; 137 chunks observed |
| **Prototype 2.c** — Streamlit | `app.py` | Implemented and exercised locally |
| **Prototype 2.d** — Tool-using agent and reflective agent | `agents/research_worker.py`, `agents/reflection_worker.py` | Implemented and exercised locally |

## 12. Remaining deliverables

- Independently review the benchmark answers and citations before reporting factual accuracy.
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
- COMP 248 — AI Systems Design, Professor Mayy Habayeb, project assignment and class labs (Weeks 8–13).
