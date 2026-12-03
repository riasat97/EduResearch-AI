# EduResearch AI — Design and Implementation Plan

## Project status

The four-agent design and a limited prototype code foundation are **proposed / implemented as source code**, respectively. Only local offline tests have been completed in this starter environment. There has been no authenticated Groq API call or live Streamlit/ChromaDB integration test here.

## 1. Design — Exact project requirement mapping

### 1.a.1 Multi-agent architecture

**Level 1: Planner / Router (Agent 1; design only).** Interprets curriculum queries and delegates work. LLM candidate: the same Groq-hosted LLM as the workers; no separate tool required. Advantage: single model provider and simpler configuration. Trade-off: external inference and errors in route classification.

**Level 2: Workers (three agents).**

1. **Research Worker (Agent 2; prototype):** Uses the custom `search_grade6_curriculum` tool to query a ChromaDB collection, then writes a cited, short answer. Uses CrewAI and Groq.
2. **Summarization Worker (Agent 3; design only):** Refines raw research findings into a clear report organized by learning expectation and supporting evidence. Would use a Groq LLM; input is retrieved source evidence.
3. **Reflection Worker (Agent 4; prototype):** Compares the drafted answer with the retrieved evidence, grades three criteria and requests at most one correction. Uses CrewAI and Groq; its metric validation is a deterministic Python function.

The **limited prototype** combines evidence retrieval and answer drafting in Agent 2, then review by Agent 4. Agents 1 and 3 are not implemented as autonomous CrewAI agents in this starter. The bounded routing is an application-level LangGraph policy, not a deployed Planner agent.

### 1.a.2 One naïve RAG capability

Source: Ontario Ministry of Education, The Ontario Curriculum, Grades 1–8: Mathematics (2020). The loader selects the Grade 6 expectations pages only from the official PDF, avoiding the JavaScript-rendered public website. Initial testing emphasizes Strand B (Number), including fractions.

Pipeline: official locally downloaded PDF → Grade 6 text extraction → RecursiveCharacterTextSplitter (1000/150) → MiniLM vectors → ChromaDB → top-k=3 similarity retrieval → Research Worker tool.

**Suggested metrics (not yet measured):** Precision@3 and Recall@3 on a labeled set of questions, MRR for ranking, answer groundedness, citation validity, average latency and abstention accuracy. Values must be reported only after testing; none are claimed here.

### 1.a.3 Reflective capability and metric justification

The Reflection Worker evaluates source support, relevance and completeness on a 0–2 scale each. A score >= 5/6, a genuine RAG tool call and valid document citations (or supported abstention) are required for a passing result. If review fails, LangGraph requests **one revision**. After the attempt cap, the interface shows a warning. An LLM self-score is an imperfect estimate, so source verification remains necessary.

### 1.b One main knowledge base and data model

ChromaDB is the shared knowledge base. Each vector record contains: `id` (SHA-256 of source URL, chunk index and content), `document` (source text), `embedding` (MiniLM vector), and metadata (`source_url`, `grade`, `subject`, `chunk_index`). Research Worker reads; Summarizer and Reflector receive the selected evidence through workflow state; Planner selects the relevant task but need not read vectors directly.

The LangGraph state stores the question, draft answer, retrieval evidence, feedback, reflection review, attempt count and tool-use flag. This short-lived state is separate from the persistent knowledge base.

### 1.c Component and sequence diagrams

Required: system architecture, UML component and UML interaction (sequence) diagrams, plus a separate detailed workflow for **each of the four agents**. Diagram drafting follows the finalized responsibilities above. No diagram is locked until code-level component mappings are checked.

### 1.d Responsible AI

Privacy: use public curriculum content; do not store student names or private school records. Fairness: do not treat one jurisdiction's curriculum as universal. Explainability: cite source page/URL for each substantive claim. Responsible AI: label uncertain outcomes, refuse unsupported responses, retain a bounded review loop and acknowledge LLM limitations.

## 2. Prototype — Required technology mapping

- **2.a** CrewAI agents and tasks; LangChain text splitting; LangGraph state and conditional route.
- **2.b** ChromaDB persistent collection, MiniLM embedding function and a retrieval tool.
- **2.c** Streamlit chat interface with session state and evidence display.
- **2.d** Research Worker (tool-using) plus Reflection Worker (evaluation and single retry).

## 3. Validation plan

A. Offline: parsing, citation validation and score policies.  
B. Environment: isolated Python 3.12, dependency installation and `pip check`.  
C. Data ingestion: official site access and content verification, index count and sample retrieval.  
D. End-to-end: actual CrewAI tool invoked, Groq response, source-cited answer, reflection and retry.  
E. UI: two grounded questions, two unsupported questions, tool-use/score logs, source references.  
F. Documentation: screenshots adjacent to the matching assignment sections; no fabricated outputs.  
G. Presentation: eight slides maximum, team participation and a working prototype demo.

## 4. References

- [Ontario Grade 6 Mathematics overview](https://www.dcp.edu.gov.on.ca/en/curriculum/elementary-mathematics/grades/g6-math/strands)
- [Ontario Grade 6 Mathematics, Strand B1](https://www.dcp.edu.gov.on.ca/en/curriculum/elementary-mathematics/grades/g6-math/strand-b/b1)
- Professor Mayy Habayeb, COMP 248 Project Assignment V1.
- Week 9 Labs 1–3: agency, CrewAI, LangGraph.
- Week 10 Labs 1–2: utility function, Groq and Streamlit.
