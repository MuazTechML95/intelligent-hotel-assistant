#!/usr/bin/env python3
"""
Gap 8 evaluation - RAG retrieval, agent tool use, and API latency.

RAG: 30 questions with PROGRAMMATIC relevance (predicates over the real
dataset: city / verified amenity / rating / aspect score / name). Reports
Hit@5 and MRR over rag.retrieve(k=10). Groundedness note: the hybrid
/search path only ever returns hotels that exist in the dataset and the
agent only formats tool results, so answers cannot invent hotels; this
eval measures retrieval quality, which is the part that can fail.

Agent: 30 queries through the rule-based backend (deterministic). Reports
first-tool selection accuracy, parameter extraction accuracy, and whether
the sentiment-filter queries actually called get_hotel_aspects.

Latency: FastAPI TestClient (in-process; excludes network and browser).
First /search call builds the ChromaDB index, so warm-up calls run first.

Outputs: evaluation/results/{rag,agent,latency}_evaluation.csv +
evaluation/FULL_EVALUATION.md
Usage: python evaluation/run_full_evaluation.py
"""
import pathlib
import statistics
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "backend"))

import pandas as pd

from hotel_assistant import agent, data_loader, rag

HOTELS = data_loader.load_hotels()
ASPECT = data_loader.load_aspect_blend()
H = HOTELS.set_index("hotel_id")
PROF = {}
for (hid, asp), s in ASPECT.groupby(["hotel_id", "aspect"])[
        "sentiment_score"].mean().items():
    PROF.setdefault(hid, {})[asp] = float(s)
CLOSED = set(HOTELS[HOTELS["verification_status"].fillna("").str.contains(
    "permanently_closed", case=False, na=False)]["hotel_id"])


def city(c):
    return lambda h: str(H.loc[h, "city"]).lower() == c.lower()


def city_and(c, fn):
    base = city(c)
    return lambda h: base(h) and fn(h)


def amen(col):
    return lambda h: str(H.loc[h, col]).strip() == "True"


def rated(min_r):
    return lambda h: pd.notna(H.loc[h, "overall_rating"]) and \
        float(H.loc[h, "overall_rating"]) >= min_r


def aspect_ge(asp, v):
    return lambda h: PROF.get(h, {}).get(asp, 0) >= v


def name_has(txt):
    return lambda h: txt.lower() in str(H.loc[h, "hotel_name"]).lower()


def type_has(txt):
    return lambda h: txt.lower() in str(H.loc[h, "hotel_type"]).lower()


RAG_QUESTIONS = [
    ("hotels in Murree", city("Murree")),
    ("best hotels in Bahawalpur", city("Bahawalpur")),
    ("places to stay in Multan", city("Multan")),
    ("hotels in Peshawar", city("Peshawar")),
    ("stay in Faisalabad", city("Faisalabad")),
    ("hotels in Rawalpindi", city("Rawalpindi")),
    ("Islamabad hotels", city("Islamabad")),
    ("Karachi hotels", city("Karachi")),
    ("Lahore hotels", city("Lahore")),
    ("hotel with a swimming pool in Bahawalpur",
     city_and("Bahawalpur", amen("swimming_pool"))),
    ("hotels with free wifi in Lahore",
     city_and("Lahore", amen("wifi_available"))),
    ("Bahawalpur hotel with restaurant and breakfast",
     city_and("Bahawalpur", lambda h: amen("restaurant")(h)
              and amen("breakfast_available")(h))),
    ("top rated hotels in Lahore", city_and("Lahore", rated(4.4))),
    ("best rated hotels in Islamabad", city_and("Islamabad", rated(4.4))),
    ("clean hotels in Lahore",
     city_and("Lahore", aspect_ge("cleanliness", 65))),
    ("hotels with good food in Karachi",
     city_and("Karachi", aspect_ge("food", 65))),
    ("friendly staff hotels in Rawalpindi",
     city_and("Rawalpindi", aspect_ge("staff", 65))),
    ("Faletti's Grand Bahawalpur", name_has("Faletti's Grand")),
    ("Pearl Continental Karachi", name_has("Pearl Continental")),
    ("Luxus Grand Lahore", city_and("Lahore", name_has("Luxus Grand"))),
    ("family hotel in Multan", city("Multan")),
    ("luxury hotels in Islamabad", city_and("Islamabad", rated(4.3))),
    ("budget hotels in Lahore",
     city_and("Lahore", lambda h: pd.notna(H.loc[h, "price_tier"])
              and float(H.loc[h, "price_tier"]) <= 2)),
    ("hotel near Mall Road Lahore", city("Lahore")),
    ("guest house in Bahawalpur",
     city_and("Bahawalpur", type_has("guest"))),
    ("motel in Bahawalpur", city_and("Bahawalpur", type_has("motel"))),
    ("hotels with parking in Lahore",
     city_and("Lahore", amen("parking_available"))),
    ("hotel with gym in Lahore", city_and("Lahore", amen("gym_available"))),
    ("romantic stay in Murree", city("Murree")),
    ("business hotel in Karachi", city("Karachi")),
]

AGENT_QUERIES = [
    # (query, expected_first_tool, expected_params, needs_aspect_tool)
    ("hotels in Lahore under 30000", "recommend_hotels",
     {"city": "Lahore", "max_price": 30000}, False),
    ("5 star hotel in Karachi", "recommend_hotels",
     {"city": "Karachi", "min_rating": 4.5}, False),
    ("hotels in Islamabad under 50000", "recommend_hotels",
     {"city": "Islamabad", "max_price": 50000}, False),
    ("Bahawalpur hotels under 10000 with pool", "recommend_hotels",
     {"city": "Bahawalpur", "max_price": 10000}, False),
    ("clean hotels in Lahore under 20000", "recommend_hotels",
     {"city": "Lahore", "max_price": 20000}, False),
    ("hotels in Multan rating above 4", "recommend_hotels",
     {"city": "Multan", "min_rating": 4.0}, False),
    ("luxury hotels in Lahore", "recommend_hotels",
     {"city": "Lahore"}, False),
    ("hotels in Peshawar under 15000", "recommend_hotels",
     {"city": "Peshawar", "max_price": 15000}, False),
    ("family hotels in Murree under 40000", "recommend_hotels",
     {"city": "Murree", "max_price": 40000}, False),
    ("hotels in Faisalabad with wifi", "recommend_hotels",
     {"city": "Faisalabad"}, False),
    ("best hotels in Rawalpindi under 25000", "recommend_hotels",
     {"city": "Rawalpindi", "max_price": 25000}, False),
    ("hotels in Karachi under 60000", "recommend_hotels",
     {"city": "Karachi", "max_price": 60000}, False),
    ("hotels in Lahore between 20000 and 50000", "recommend_hotels",
     {"city": "Lahore", "max_price": 50000}, False),
    ("swimming pool hotels in Bahawalpur", "recommend_hotels",
     {"city": "Bahawalpur"}, False),
    ("hotels in Islamabad rating above 4.5", "recommend_hotels",
     {"city": "Islamabad", "min_rating": 4.5}, False),
    ("I want a peaceful place in the mountains", "search_hotels", {}, False),
    ("somewhere nice for a honeymoon", "search_hotels", {}, False),
    ("a quiet place to relax with family", "search_hotels", {}, False),
    ("best place for a weekend trip", "search_hotels", {}, False),
    ("I need a comfortable stay", "search_hotels", {}, False),
    ("show me some good hotels", "search_hotels", {}, False),
    ("a hotel with a nice view", "search_hotels", {}, False),
    ("places to stay for a wedding trip", "search_hotels", {}, False),
    ("I want to explore northern areas", "search_hotels", {}, False),
    ("a cozy place in winter", "search_hotels", {}, False),
    ("hotels in Lahore with no bad reviews", "recommend_hotels",
     {"city": "Lahore"}, True),
    ("clean hotels in Islamabad, no negative reviews please",
     "recommend_hotels", {"city": "Islamabad"}, True),
    ("I don't want a hotel with bad reviews in Karachi",
     "recommend_hotels", {"city": "Karachi"}, True),
    ("hotels in Multan without negative feedback", "recommend_hotels",
     {"city": "Multan"}, True),
    ("no ganda hotel in Lahore", "recommend_hotels",
     {"city": "Lahore"}, True),
]


def eval_rag():
    col = rag.get_collection()
    if col.count() == 0:
        docs = rag.build_documents(HOTELS, ASPECT,
                                   data_loader.load_reviews())
        rag.index_hotels(docs, collection=col)
    rows = []
    for q, relevant in RAG_QUESTIONS:
        res = rag.retrieve(q, k=10, collection=col)
        ids = [r["hotel_id"] for r in res
               if r["hotel_id"] in H.index and r["hotel_id"] not in CLOSED]
        rel_ids = [h for h in H.index
                   if h not in CLOSED and relevant(h)]
        ranks = [i + 1 for i, h in enumerate(ids) if relevant(h)]
        rows.append({"question": q, "relevant_in_dataset": len(rel_ids),
                     "hit@5": 1 if ranks and ranks[0] <= 5 else 0,
                     "mrr": (1 / ranks[0]) if ranks else 0.0})
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "evaluation" / "results" / "rag_evaluation.csv",
              index=False)
    return df


def eval_agent():
    ctx = agent.AgentContext(HOTELS, ASPECT,
                             chroma_collection=rag.get_collection())
    rows = []
    for q, exp_tool, exp_params, needs_asp in AGENT_QUERIES:
        out = agent.chat(q, ctx, backend="rule")
        trace = out["trace"]
        first = trace[0]["tool"] if trace else None
        args = trace[0]["args"] if trace else {}
        checked = correct = 0
        for k, v in exp_params.items():
            checked += 1
            got = args.get(k)
            if isinstance(v, (int, float)):
                ok = got is not None and abs(float(got) - v) < 1e-6
            else:
                ok = str(got).lower() == str(v).lower()
            correct += 1 if ok else 0
        rows.append({"query": q, "expected_tool": exp_tool,
                     "first_tool": first,
                     "tool_ok": first == exp_tool,
                     "params_checked": checked, "params_correct": correct,
                     "aspect_tool_called": any(
                         t["tool"] == "get_hotel_aspects" for t in trace),
                     "needs_aspect_tool": needs_asp})
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "evaluation" / "results" / "agent_evaluation.csv",
              index=False)
    return df


def eval_latency():
    from fastapi.testclient import TestClient
    import main
    c = TestClient(main.app)
    calls = [
        ("POST /recommend (pakistani)",
         lambda: c.post("/recommend", json={"query": "hotels in Lahore"})),
        ("POST /recommend (global)",
         lambda: c.post("/recommend", json={"query": "hotels in France",
                                            "dataset": "global"})),
        ("POST /search (semantic)",
         lambda: c.post("/search", json={"query": "clean hotels Lahore"})),
        ("POST /chat (rule-based)",
         lambda: c.post("/chat", json={"message": "hotels in Lahore "
                                               "under 30000"})),
    ]
    rows = []
    for name, fn in calls:
        fn(); fn()  # warm-up (incl. first-time RAG indexing)
        times = []
        for _ in range(15):
            t0 = time.perf_counter()
            fn()
            times.append((time.perf_counter() - t0) * 1000)
        times.sort()
        rows.append({"endpoint": name, "runs": len(times),
                     "mean_ms": round(statistics.mean(times), 1),
                     "p50_ms": round(times[len(times) // 2], 1),
                     "p95_ms": round(times[int(len(times) * 0.95) - 1], 1)})
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "evaluation" / "results" / "latency_evaluation.csv",
              index=False)
    return df


def main():
    rag_df = eval_rag()
    agent_df = eval_agent()
    lat_df = eval_latency()
    tool_acc = agent_df["tool_ok"].mean()
    pc = agent_df["params_correct"].sum()
    pk = agent_df["params_checked"].sum()
    asp = agent_df[agent_df["needs_aspect_tool"]]["aspect_tool_called"].mean()
    lines = ["# Full Evaluation (Gap 8) - RAG, Agent, Latency", "",
             "## RAG retrieval (30 questions, programmatic relevance)", "",
             f"- Hit@5: **{rag_df['hit@5'].mean():.4f}**",
             f"- MRR: **{rag_df['mrr'].mean():.4f}**",
             "- Per-question detail: evaluation/results/rag_evaluation.csv",
             "",
             "Groundedness: the agent and hybrid search only ever return "
             "hotels that exist in the dataset (tool results are formatted, "
             "never invented), so answer faithfulness reduces to retrieval "
             "quality, measured above.", "",
             "## Agent tool use (30 queries, rule-based backend)", "",
             f"- First-tool selection accuracy: **{tool_acc:.4f}**",
             f"- Parameter extraction accuracy: **{pc}/{pk} "
             f"({pc / pk:.4f})**",
             f"- Sentiment-filter queries that called get_hotel_aspects: "
             f"**{asp:.4f}** of those needing it",
             "- Per-query detail: evaluation/results/agent_evaluation.csv",
             "",
             "## Latency (TestClient, in-process, warm, 15 runs)", "",
             "| endpoint | mean ms | p50 ms | p95 ms |",
             "|---|---|---|---|"]
    for _, r in lat_df.iterrows():
        lines.append(f"| {r['endpoint']} | {r['mean_ms']} | {r['p50_ms']} "
                     f"| {r['p95_ms']} |")
    lines += ["",
              "Note: in-process timings exclude network and browser time; "
              "the first /search call on a fresh machine also builds the "
              "ChromaDB index (one-off).", ""]
    (ROOT / "evaluation" / "FULL_EVALUATION.md").write_text("\n".join(lines))
    print(f"RAG Hit@5 {rag_df['hit@5'].mean():.4f} | MRR "
          f"{rag_df['mrr'].mean():.4f}")
    print(f"Agent tool acc {tool_acc:.4f} | params {pc}/{pk} | "
          f"aspect-tool {asp:.4f}")
    print(lat_df.to_string(index=False))
    print("Saved evaluation/FULL_EVALUATION.md + results CSVs")


if __name__ == "__main__":
    main()
