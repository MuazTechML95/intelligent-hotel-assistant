"""Vercel entrypoint for the Intelligent Hotel Assistant backend.

The FastAPI app lives in backend/main.py and expects the project-root
layout (backend/ + src/ + data/). This file only adapts it to Vercel:
- adds backend/ and src/ to sys.path
- strips the /api prefix (the frontend calls /api/recommend etc.)
- copies the bundled ChromaDB index to /tmp (Vercel's filesystem is
  read-only outside /tmp) and points caches at /tmp
"""
import os
import shutil
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(_HERE, "..")

# Writable cache dirs (Vercel serverless fs is read-only except /tmp).
# HOME must be forced to /tmp BEFORE chromadb is imported: ChromaDB's
# DefaultEmbeddingFunction caches its ONNX model under
# Path.home()/.cache/chroma/... and Vercel's real HOME is read-only
# (live bug 2026-12-23: HTTP 503 "[Errno 30] Read-only file system").
os.environ["HOME"] = "/tmp"
os.environ.setdefault("HF_HOME", "/tmp/hf_cache")
os.environ.setdefault("XDG_CACHE_HOME", "/tmp")

# ChromaDB needs a writable directory: copy the bundled index to /tmp.
_SRC_CHROMA = os.path.join(ROOT, "data", "chroma_db")
_DST_CHROMA = "/tmp/chroma_db"
if os.path.isdir(_SRC_CHROMA) and not os.path.isdir(_DST_CHROMA):
    try:
        shutil.copytree(_SRC_CHROMA, _DST_CHROMA)
    except Exception:
        pass

sys.path.insert(0, os.path.join(ROOT, "backend"))
sys.path.insert(0, os.path.join(ROOT, "src"))

# Point RAG at the /tmp copy before the app imports it.
try:
    import hotel_assistant.rag as _rag

    if os.path.isdir(_DST_CHROMA):
        _rag.CHROMA_DIR = _DST_CHROMA
except Exception:
    pass

from main import app as _app


class _StripApiPrefix:
    """Frontend calls /api/recommend; the FastAPI routes are /recommend."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            path = scope.get("path", "")
            if path == "/api":
                scope["path"] = "/"
            elif path.startswith("/api/"):
                scope["path"] = path[4:]
        await self.app(scope, receive, send)


app = _StripApiPrefix(_app)
