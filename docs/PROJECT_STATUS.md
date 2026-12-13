# COMP 248 Team 7 — Prototype verification

December 13, 2026 · Local changes on top of PR #1 (68554f0) · Windows, eduresearch-248, Python 3.12.16

## 1.a.1 and 2.a–2.d — Implementation

LangGraph coordinates two CrewAI workers. The Research Worker calls the ChromaDB tool directly. The Reflection Worker scores the result. Planning and separate summarization agents remain design concepts. The UI retains its existing Fast and Thorough controls.

- A research attempt can make two searches with up to three passages each. Repeated passages keep their IDs. The reviewer and UI receive the same evidence from the final attempt.
- Approval requires evidence from a successful search, valid references or a standalone justified abstention, source support of 2/2 and at least 5/6 overall. Fast flags a failed review. Thorough allows one revision with fresh evidence.
- A Streamlit test reproduced the missing topic on “Can you explain that with an example?” after a fractions question. Recognized follow-ups now pass only the previous user question as context. This rule covers common explicit follow-ups and can miss other wording.
- The original 23 tests and 15 new tests passed. Dependency checks passed. Local static checks covered seven application modules with third-party imports skipped.

## 1.a.2 — Retrieval

Shehara’s original evaluator and all four original tests remain in place. Both runs use the same Grade 6 source and 137 passages. The current index was reused.

| Scoring on 14 labelled questions | Precision@3 | Recall@3 | Hit Rate@3 | MRR@3 |
| --- | ---: | ---: | ---: | ---: |
| PR #1 review | 0.500 | 0.407 | 0.929 | 0.809 |
| Refined labels | 0.500 | 0.504 | 1.000 | 0.833 |

The change measures revised labels. Retrieval logic stayed fixed. Q02 targets comparison (B1.3), Q03 decimal operations (B2.7, B2.8, B2.11). The Q04 and Q14 labels match reviewed content in chunks 33–35 and 111–113 respectively. All 16 CSV rows were checked. Mean retrieval time was 0.034 s after initialization. The two out-of-scope distances overlap the range of valid searches in one case, so no threshold is applied.

## 1.a.3 — Live workflow

Run `python -m evaluation.workflow_eval --ids Q01 Q14 Q15 --pause 15` for a small comparison. The first complete paired run used Groq openai/gpt-oss-20b and the existing collection, with initialization and inter-request pauses outside the timer. The order alternated. The results below precede the final instruction clarifying mandatory retrieval before abstention.

| Question | Fast seconds | Thorough seconds | Fast / Thorough approval |
| --- | ---: | ---: | --- |
| Q01 Fractions, decimals and percents | 11.694 | 51.297 | Pass / Pass |
| Q14 Grid location | 1.525 | 9.588 | Pass / Pass |
| Q15 Capital of Japan | 1.349 | 1.912 | Flag / Flag |

| Measure | Fast | Thorough |
| --- | ---: | ---: |
| Valid references on cited responses | 2/2 | 2/2 |
| Successful final retrieval | 2/3 | 2/3 |
| Mean final reflection score | 5.67/6 | 6.00/6 |
| Approved | 2/3 | 2/3 |
| Out-of-scope abstention | 1/1 | 1/1 |
| Revisions that achieved approval | No revision | 0/1 |
| Mean research / reflection / total seconds | 3.984 / 0.863 / 4.856 | 9.865 / 11.062 / 20.932 |

The two Q15 answers abstained without searching. Both were flagged despite 6/6 final scores. Thorough revised once and stopped. Q01 had no revision in either mode. Its latency difference accounts for most of the observed time gap. Each pair was run once, so the measurements cannot establish a typical speedup.

Before these changes, Fast Q01 passed at 5/6 with only 1/2 source support in 42.616 s. Q15 was flagged at 1/6 in 21.952 s. These individual runs illustrate behavior under variable provider latency.

### Follow-up checks

After clarifying the search instruction, `python -m evaluation.workflow_eval --ids Q15 Q16 --pause 15` tested Japan's capital and Grade 12 physics. Fast gave two standalone abstentions, used the tool once across both questions and passed 1/2. Thorough retrieved evidence on both, gave one standalone abstention and passed 1/2. The other answer added claims to its abstention and failed validation despite a 6/6 review. The single revision did not achieve approval. Mean total times were 5.501 s Fast and 2.755 s Thorough. This is a separate sample with a different prompt.

Local results under `evaluation/results/`:

- `rag_eval_results.csv` for all 16 retrieval questions.
- `workflow_20261213T050738565923Z.csv` for the six paired trials.
- `workflow_20261213T051105150550Z.csv` for the four follow-up trials.

Earlier partial files were excluded. Groq throttled requests and rejected an extra search during early runs. The tool now has a two-search budget and the provider has bounded retries for rate limits. The evaluator records failures separately, excludes them from summary metrics and exits with a failure code when trials fail.

A temporary local Streamlit server loaded the index and passed the mode-switch and reset checks. Live AppTest kept the topic across the fractions question and follow-up. The first answer was flagged (27.8 s). The follow-up gave a fractions example and passed (46.8 s, five unique passages across two tool calls). These include app overhead and are separate from the paired comparison.

The initial CLI fractions run returned parenthesized citations and failed validation. The final formatter normalizes complete parenthesized or grouped source IDs before review and preserves unknown IDs for rejection. The paired measurements above predate that formatting fix. Rechecking all ten saved responses left their text and approval decisions unchanged. The CLI rerun completed after two attempts with valid IDs and a 5/6 score. Source support was 1/2, so approval was withheld.

## Limits and next steps

No independent human answer grades were assigned. The agents share a provider and an automated review can be wrong. The model can skip the tool or append unsupported claims even with focused prompts. Failed answers remain visible with a warning for inspection. The label set is small, and exact text anchors depend on the current source. Repeat the paired sample under comparable load and have a teammate grade each answer against its cited passages before drawing accuracy or performance conclusions. Keep the report and diagrams for the separate documentation review.
