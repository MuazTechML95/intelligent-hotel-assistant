# Full Evaluation (Gap 8) - RAG, Agent, Latency

## RAG retrieval (30 questions, programmatic relevance)

- Hit@5: **0.6667**
- MRR: **0.5842**
- Per-question detail: evaluation/results/rag_evaluation.csv

Groundedness: the agent and hybrid search only ever return hotels that exist in the dataset (tool results are formatted, never invented), so answer faithfulness reduces to retrieval quality, measured above.

## Agent tool use (30 queries, rule-based backend)

- First-tool selection accuracy: **1.0000**
- Parameter extraction accuracy: **32/32 (1.0000)**
- Sentiment-filter queries that called get_hotel_aspects: **1.0000** of those needing it
- Per-query detail: evaluation/results/agent_evaluation.csv

## Latency (TestClient, in-process, warm, 15 runs)

| endpoint | mean ms | p50 ms | p95 ms |
|---|---|---|---|
| POST /recommend (pakistani) | 32.3 | 31.6 | 34.6 |
| POST /recommend (global) | 20.0 | 18.9 | 24.8 |
| POST /search (semantic) | 602.7 | 568.6 | 740.5 |
| POST /chat (rule-based) | 44.8 | 42.3 | 53.4 |

Note: in-process timings exclude network and browser time; the first /search call on a fresh machine also builds the ChromaDB index (one-off).
