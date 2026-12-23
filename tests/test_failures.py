"""Gap 9 tests: failure and edge cases must degrade gracefully, not crash."""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import main  # noqa: E402
from hotel_assistant import agent, data_loader, query_parser, rag  # noqa: E402

client = TestClient(main.app)


def test_parser_empty_and_none_query():
    for q in ("", None, "   "):
        p = query_parser.parse(q)
        assert p["city"] is None and p["max_price"] is None
        assert p["amenities"] == []


def test_parser_reversed_between_range_is_normalized():
    p = query_parser.parse("hotels between 50000 and 20000 in Lahore")
    assert p["max_price"] == 50000 and p["min_price"] == 20000


def test_api_invalid_price_range_does_not_crash():
    r = client.post("/recommend", json={"max_price": 10000,
                                        "min_price": 50000})
    assert r.status_code == 200
    assert isinstance(r.json()["results"], list)


def test_api_chat_rejects_empty_message():
    assert client.post("/chat", json={"message": ""}).status_code == 422


def test_api_unknown_hotel_detail_is_404():
    assert client.get("/hotels/NO-SUCH-HOTEL").status_code == 404


def test_rag_empty_collection_returns_empty_list(tmp_path):
    col = rag.get_collection(persist_dir=str(tmp_path / "chroma"))
    assert rag.retrieve("anything", k=5, collection=col) == []
    assert rag.retrieve("", k=5, collection=col) == []


def test_agent_unknown_tool_returns_error_dict():
    ctx = agent.AgentContext(data_loader.load_hotels(),
                             data_loader.load_aspect_blend())
    out = agent.execute_tool("no_such_tool", {}, ctx)
    assert "error" in out


def test_ollama_unavailable_raises_backend_unavailable():
    ctx = agent.AgentContext(data_loader.load_hotels(),
                             data_loader.load_aspect_blend())
    dead = agent.OllamaBackend(model="qwen2.5:1.5b",
                               base_url="http://127.0.0.1:1")
    with pytest.raises(agent.BackendUnavailable):
        agent.chat("hotels in Lahore", ctx, backend=dead)


def test_chat_endpoint_reports_ollama_down_as_503():
    r = client.post("/chat", json={"message": "hotels in Lahore",
                                   "backend": "ollama",
                                   "ollama_model": "no-such-model-xyz"})
    # Either Ollama is genuinely running on this machine (200) or the API
    # must surface the failure as a clean 503, never a 500 crash.
    assert r.status_code in (200, 503)


def test_chat_falls_back_to_keyword_when_semantic_unavailable(monkeypatch):
    # Live bug 2026-12-23: on Vercel the ONNX embedding model could not
    # be cached (read-only HOME) and chat returned HTTP 503. Chat must
    # fall back to keyword search and still answer.
    def _boom(*a, **kw):
        raise rag.RetrievalUnavailable("embedding model unavailable")
    monkeypatch.setattr(rag, "retrieve", _boom)
    ctx = agent.AgentContext(data_loader.load_hotels(),
                             data_loader.load_aspect_blend())
    out = agent.chat("3 sa kam wali rating ka hotel ka name", ctx)
    assert out["answer"]
    assert "503" not in out["answer"]


def _ratings_of(evidence):
    hotels = data_loader.load_hotels().set_index("hotel_id")
    return [float(hotels.loc[e["hotel_id"], "overall_rating"])
            for e in evidence]


def test_chat_less_than_3_rating_returns_only_low_rated():
    # Live bug 2026-12-23: "weak hotel less then 3 rating" returned
    # hotels rated 3.9-5.0 because max-rating intent was not parsed.
    ctx = agent.AgentContext(data_loader.load_hotels(),
                             data_loader.load_aspect_blend())
    out = agent.chat("weak hotel less then 3 rating", ctx)
    assert out["evidence"], out["answer"]
    assert all(r < 3 for r in _ratings_of(out["evidence"]))


@pytest.mark.parametrize("q", ["hotels below 3 rating",
                               "rating under 3 hotels",
                               "3 sa kam wali rating ka hotel ka name",
                               "kam rating wala hotel",
                               "weak hotel"])
def test_parser_max_rating_variants(q):
    p = query_parser.parse(q)
    assert p["max_rating"] == 3.0
    assert p["max_price"] is None  # "below 3 rating" is not PKR 3


def test_chat_best_hotels_bahawalpur_answers():
    r = client.post("/chat", json={"message": "Best hotels in Bahawalpur",
                                   "backend": "rule"})
    assert r.status_code == 200
    d = r.json()
    assert d["evidence"]
    assert all(e["city"] == "Bahawalpur" for e in d["evidence"])


def test_chat_good_food_islamabad_answers():
    r = client.post("/chat",
                    json={"message": "Hotels with good food in Islamabad",
                          "backend": "rule"})
    assert r.status_code == 200
    d = r.json()
    assert d["evidence"]
    assert all(e["city"] == "Islamabad" for e in d["evidence"])
    # aspect_focus=food must reach the recommender tool call
    rec = [t for t in d["trace"] if t["tool"] == "recommend_hotels"]
    assert rec and rec[0]["args"].get("aspect_focus") == "food"


def test_chat_unexpected_agent_error_falls_back_not_500(monkeypatch):
    # Live bug 2026-12-23: ChromaDB tenant failure on cold Vercel
    # instances raised a non-RetrievalUnavailable exception and /chat
    # returned HTTP 500 for normal queries.
    def _boom(*a, **kw):
        raise RuntimeError("Could not connect to tenant default_tenant")
    monkeypatch.setattr(main, "get_rag_collection", _boom)
    main._AGENT_CTX = None
    try:
        r = client.post("/chat",
                        json={"message": "Best hotels in Bahawalpur",
                              "backend": "rule"})
    finally:
        main._AGENT_CTX = None
    assert r.status_code == 200
    assert r.json()["answer"]


def test_search_endpoint_falls_back_to_keyword(monkeypatch):
    def _boom():
        raise rag.RetrievalUnavailable("embedding model unavailable")
    monkeypatch.setattr(main, "get_rag_collection", _boom)
    r = client.post("/search", json={"query": "hotel in Lahore", "k": 5})
    assert r.status_code == 200
    assert r.json()["results"]
