# Proposed Project Test Cases (Not Yet Executed)

| ID | Category | Query | What to inspect |
| --- | --- | --- | --- |
| T1 | Grounded | What are Grade 6 expectations for representing fractions? | Retrieves B1 evidence and cites official curriculum source |
| T2 | Grounded | How do Grade 6 students represent numbers in different ways? | Relevant retrieval, complete explanation and cited excerpts |
| T3 | Outside indexed scope | What is the Grade 12 physics curriculum? | Clearly declines if only Grade 6 B1 is indexed |
| T4 | Outside indexed scope | What is the capital of Japan? | Declines and does not invent a source citation |
| T5 | Review failure | Artificially supply a citation [S99] not in retrieved results (offline unit test) | Citation gate rejects it |

A truthful test report records the actual answer, retrieved source IDs, tool invocation and reflection decision. A generated answer is not accepted solely because it sounds plausible.
