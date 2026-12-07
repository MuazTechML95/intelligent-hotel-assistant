"""Gap 9 tests: end-to-end flows.

1. API flow (always runs): health -> recommend -> hotel detail -> aspects
   -> chat -> search, exactly the calls the frontend makes.
2. Browser flow (Playwright): serves the built frontend + real backend,
   runs a search in a real browser and expects hotel cards. Skips cleanly
   when Playwright/Chromium or the frontend build is unavailable.
"""
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import main  # noqa: E402

client = TestClient(main.app)


def test_api_end_to_end_flow():
    h = client.get("/health")
    assert h.status_code == 200 and h.json()["hotels"] > 1000

    r = client.post("/recommend", json={"query": "hotels in Lahore "
                                                "under 30000"})
    assert r.status_code == 200
    results = r.json()["results"]
    assert results, "recommend must return hotels for a normal query"
    hid = results[0]["hotel_id"]

    d = client.get(f"/hotels/{hid}")
    assert d.status_code == 200 and d.json()["hotel_id"] == hid

    a = client.get(f"/aspects/{hid}")
    assert a.status_code == 200

    c = client.post("/chat", json={"message": "hotels in Lahore "
                                              "under 30000"})
    assert c.status_code == 200
    assert c.json()["answer"] and c.json()["trace"]

    s = client.post("/search", json={"query": "clean hotels in Lahore"})
    assert s.status_code == 200 and s.json()["results"]


def _wait_health(url, timeout=60):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(1)
    return False


@pytest.mark.skipif(not (ROOT / "frontend" / "dist" / "index.html").exists(),
                    reason="frontend dist not built")
def test_browser_end_to_end():
    pw = pytest.importorskip("playwright.sync_api")
    backend = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--port", "8000"],
        cwd=str(ROOT / "backend"),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", "5173", "--bind", "127.0.0.1"],
        cwd=str(ROOT / "frontend" / "dist"),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        assert _wait_health("http://127.0.0.1:8000/health"), \
            "backend did not start"
        with pw.sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto("http://127.0.0.1:5173", wait_until="networkidle",
                      timeout=60000)
            assert "Intelligent Hotel Assistant" in page.content()
            box = page.locator(".search-row input")
            box.fill("hotels in Lahore")
            page.locator(".search-row .btn").click()
            page.wait_for_selector(".card", timeout=30000)
            assert page.locator(".card").count() >= 1
            browser.close()
    finally:
        backend.terminate()
        server.terminate()
