# CF / Hybrid Evaluation (Gap 1)

Test sessions evaluated: **51** (sampled leave-one-out, seed 7; 49 sampled negatives per session).

| alpha | method | sessions | precision@10 | recall@10 | ndcg@10 |
|---|---|---|---|---|---|
| 0.0 | CF only | 51 | 0.0451 | 0.451 | 0.2231 |
| 0.1 | Hybrid | 51 | 0.051 | 0.5098 | 0.2437 |
| 0.2 | Hybrid | 51 | 0.0608 | 0.6078 | 0.3157 |
| 0.3 | Hybrid | 51 | 0.0706 | 0.7059 | 0.3943 |
| 0.4 | Hybrid | 51 | 0.0706 | 0.7059 | 0.4428 |
| 0.5 | Hybrid | 51 | 0.0706 | 0.7059 | 0.4719 |
| 0.6 | Hybrid | 51 | 0.0725 | 0.7255 | 0.4676 |
| 0.7 | Hybrid | 51 | 0.0725 | 0.7255 | 0.4631 |
| 0.8 | Hybrid | 51 | 0.0725 | 0.7255 | 0.4633 |
| 0.9 | Hybrid | 51 | 0.0725 | 0.7255 | 0.4719 |
| 1.0 | CBF only | 51 | 0.098 | 0.9804 | 0.7239 |

Best NDCG@10: **0.7239** at alpha=1.0 (CBF only).

**Honesty note:** interactions are SIMULATED (personas built on the same hotel features the CBF uses), so these numbers may be optimistic / circular. They demonstrate that the hybrid mechanism works end-to-end; they are not evidence about real users. No claim is made that Hybrid beats CBF unless the table above shows it.
