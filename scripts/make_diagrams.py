#!/usr/bin/env python3
"""
Gap 11 - Regenerate the architecture and ER diagrams (docs/).

Reflects the post-gap-closing system: amenity filters, interactions +
hotel_amenities tables, the CF/hybrid component, and chat evidence.
Pure PIL drawing so it runs anywhere Pillow is installed.

Usage: python scripts/make_diagrams.py
"""
import pathlib

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DOCS.mkdir(exist_ok=True)

BG = (13, 17, 23)
BOX = (22, 30, 42)
EDGE = (56, 189, 248)
TXT = (226, 232, 240)
SUB = (148, 163, 184)
ACC = (45, 212, 191)


def font(sz, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(name, sz)
    except Exception:
        return ImageFont.load_default()


def box(d, xy, title, lines, edge=EDGE, title_color=ACC):
    x0, y0, x1, y1 = xy
    d.rounded_rectangle(xy, radius=10, fill=BOX, outline=edge, width=2)
    d.text((x0 + 14, y0 + 10), title, font=font(20, True), fill=title_color)
    for i, ln in enumerate(lines):
        d.text((x0 + 14, y0 + 44 + i * 24), ln, font=font(16), fill=TXT)


def arrow(d, p0, p1, color=SUB):
    d.line([p0, p1], fill=color, width=3)
    x, y = p1
    d.polygon([(x, y), (x - 9, y - 5), (x - 9, y + 5)], fill=color)


def architecture():
    W, H = 1500, 940
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((40, 26), "Intelligent Hotel Assistant — System Architecture",
           font=font(28, True), fill=TXT)
    d.text((40, 62), "Updated 2026-11-17 (after gap closing)",
           font=font(17), fill=SUB)

    box(d, (40, 110, 460, 260), "Frontend (React + Vite)",
        ["Hotel Search + filters (city, budget,",
         "rating, amenities, Session/CF)",
         "Model Lab: chat + tool trace + evidence",
         "Hotel detail: aspect bars + map (Leaflet)"])
    box(d, (560, 110, 1060, 260), "Backend (FastAPI)",
        ["POST /recommend   POST /search (RAG)",
         "POST /chat (agent)   GET /hotels/{id}",
         "GET /health   GET /aspects/{hotel_id}"])
    box(d, (1140, 110, 1460, 260), "Optional LLM",
        ["Ollama (local, offline)",
         "qwen2.5:1.5b verified",
         "Rule-based fallback is",
         "the default backend"])

    box(d, (40, 330, 460, 560), "Recommender (hybrid)",
        ["CBF: rating .35 + aspects .30",
         "  + value .20 + tier .15",
         "Cosine preference match (0.10)",
         "Amenity hard filters + relax notices",
         "CF: item-item cosine (collaborative.py)",
         "Hybrid: alpha*CBF + (1-alpha)*CF"])
    box(d, (560, 330, 1060, 560), "AI components",
        ["ABSA: lexicon + DeBERTa-v3 blend",
         "BERT sentiment (515K, 87.37%)",
         "  merged as global 5th feature",
         "RAG: ChromaDB (cosine, MiniLM)",
         "Agent tools: recommend_hotels,",
         "  search_hotels, get_hotel_aspects,",
         "  get_hotel_details"])
    box(d, (1140, 330, 1460, 560), "Query understanding",
        ["query_parser: city, PKR prices,",
         "star/rating, tier, amenities,",
         "aspect focus",
         "Rating filter relaxes with a",
         "notice instead of empty results"])

    box(d, (40, 640, 700, 890), "Data (real, provenance-tracked)",
        ["hotels_processed.csv — 1,483 PK hotels, 9 cities",
         "hotel_reviews.csv — 82 reviews (29 hotels)",
         "hotel_aspect_sentiment / _transformer.csv",
         "hotel_amenities.csv — normalized amenities (Gap 3)",
         "interactions_simulated.csv — SIMULATED (Gap 1)",
         "global/ — 1,492 EU hotels, 515K reviews",
         "PostgreSQL optional (database/schema.sql, 6 tables)"])
    box(d, (800, 640, 1460, 890), "Evaluation (evaluation/)",
        ["Recommender: NDCG@10 0.758, P@5 0.617",
         "CF vs CBF vs Hybrid (simulated data)",
         "ABSA: 106 hand-labelled clauses",
         "Sentiment: P/R/F1 + confusion matrix",
         "RAG Hit@5 / MRR · Agent tool accuracy",
         "Latency p50/p95 · 90 automated tests"])

    arrow(d, (460, 185), (560, 185))
    arrow(d, (1060, 185), (1140, 185))
    arrow(d, (700, 260), (700, 330))
    arrow(d, (250, 260), (250, 330))
    arrow(d, (1300, 260), (1300, 330))
    arrow(d, (250, 560), (250, 640))
    arrow(d, (810, 560), (810, 640))
    arrow(d, (1060, 445), (1140, 445))
    img.save(DOCS / "architecture.png")
    print("docs/architecture.png")


def er():
    W, H = 1500, 900
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((40, 26), "Database ER Diagram — hotel_assistant (6 tables)",
           font=font(28, True), fill=TXT)
    d.text((40, 62), "database/schema.sql · updated 2026-11-17 "
           "(interactions + hotel_amenities added)",
           font=font(17), fill=SUB)

    box(d, (500, 110, 1000, 330), "hotels",
        ["PK hotel_id", "hotel_name, hotel_type, city, address",
         "latitude, longitude, overall_rating",
         "amenity columns (pool, restaurant, ...)",
         "price_pkr_snapshot + price_source",
         "amenities_source_url / date_checked /",
         "amenities_verification_status"])
    box(d, (40, 110, 440, 300), "hotel_reviews",
        ["PK review_id", "FK hotel_id -> hotels",
         "review_text, review_score", "source_platform, review_url"])
    box(d, (1060, 110, 1460, 300), "hotel_amenities (Gap 3)",
        ["PK (hotel_id, amenity)", "FK hotel_id -> hotels",
         "value True/False/Unknown", "source_url, date_checked",
         "verification_status"])
    box(d, (40, 420, 440, 610), "hotel_aspect_sentiment",
        ["PK (hotel_id, aspect)", "FK hotel_id -> hotels",
         "sentiment_label, sentiment_score",
         "confidence, review_count (lexicon)"])
    box(d, (560, 420, 940, 610), "hotel_aspect_transformer",
        ["PK (hotel_id, aspect)", "FK hotel_id -> hotels",
         "sentiment_score, sentiment_label",
         "n_reviews, mean_conf (DeBERTa-v3)"])
    box(d, (1060, 420, 1460, 640), "interactions (Gap 1)",
        ["PK interaction_id", "FK hotel_id -> hotels",
         "session_id (anonymous)",
         "interaction_type view/click/like/",
         "dislike/rating/bookmark",
         "rating (nullable), timestamp",
         "source: simulated | real"])

    for (x0, y0, x1, y1) in [(500, 180, 440, 180), (1000, 180, 1060, 180),
                             (600, 330, 300, 420), (750, 330, 750, 420),
                             (950, 330, 1250, 420)]:
        d.line([(x0, y0), (x1, y1)], fill=EDGE, width=3)
    img.save(DOCS / "er_diagram.png")
    print("docs/er_diagram.png")


if __name__ == "__main__":
    architecture()
    er()
