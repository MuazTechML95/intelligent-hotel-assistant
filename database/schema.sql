-- ============================================================
-- Intelligent Hotel Assistant — PostgreSQL schema (FYP)
-- Database: hotel_assistant
-- ============================================================
-- HOW TO USE (in psql):
--   1. CREATE DATABASE hotel_assistant;
--   2. \c hotel_assistant
--   3. \i schema.sql
--   4. Import the CSVs from the project's data/ folder:
--        \copy hotels FROM 'data/hotels_processed.csv' WITH (FORMAT csv, HEADER true);
--        \copy hotel_reviews FROM 'data/hotel_reviews.csv' WITH (FORMAT csv, HEADER true);
--        \copy hotel_aspect_sentiment FROM 'data/hotel_aspect_sentiment.csv' WITH (FORMAT csv, HEADER true);
--        \copy hotel_aspect_transformer FROM 'data/hotel_aspect_transformer.csv' WITH (FORMAT csv, HEADER true);
--      (Use the full path to each CSV if psql runs from another folder.)
-- ============================================================

CREATE TABLE IF NOT EXISTS hotels (
    hotel_id               TEXT PRIMARY KEY,
    hotel_name             TEXT,  -- nullable: some OSM-sourced rows have no name (e.g. BWP-003); unknown stays NULL
    hotel_type             TEXT,
    city                   TEXT,
    full_address           TEXT,
    latitude               DOUBLE PRECISION,
    longitude              DOUBLE PRECISION,
    google_maps_url        TEXT,
    hotel_description      TEXT,
    room_types             TEXT,
    booking_url            TEXT,
    overall_rating         DOUBLE PRECISION,
    rating_scale           DOUBLE PRECISION,
    total_review_count     DOUBLE PRECISION,  -- CSV stores counts as '108.0'; INTEGER rejects that on \copy
    source_platform        TEXT,
    swimming_pool          TEXT,
    restaurant             TEXT,
    breakfast_available    TEXT,
    wifi_available         TEXT,
    parking_available      TEXT,
    air_conditioning       TEXT,
    gym_available          TEXT,
    room_service           TEXT,
    laundry_service        TEXT,
    family_friendly        TEXT,
    conference_facilities  TEXT,
    airport_shuttle        TEXT,
    wheelchair_accessibility TEXT,
    pet_friendly           TEXT,
    smoking_policy         TEXT,
    source_name            TEXT,
    source_url             TEXT,
    source_type            TEXT,
    date_collected         TEXT,
    verification_status    TEXT,
    data_completeness      DOUBLE PRECISION,
    price_tier             DOUBLE PRECISION,
    price_tier_source      TEXT,
    price_pkr_snapshot     DOUBLE PRECISION,
    price_snapshot_date    TEXT,
    price_checkin          TEXT,
    price_checkout         TEXT,
    price_source           TEXT,
    amenities_source_url   TEXT,
    amenities_date_checked TEXT,
    amenities_verification_status TEXT
);

CREATE TABLE IF NOT EXISTS hotel_reviews (
    hotel_id            TEXT NOT NULL REFERENCES hotels(hotel_id),
    review_id           TEXT PRIMARY KEY,
    source_platform     TEXT,
    review_url          TEXT,
    review_text         TEXT,
    review_date         TEXT,
    review_score        DOUBLE PRECISION,
    date_collected      TEXT,
    verification_status TEXT
);

CREATE TABLE IF NOT EXISTS hotel_aspect_sentiment (
    hotel_id        TEXT NOT NULL REFERENCES hotels(hotel_id),
    aspect          TEXT NOT NULL,
    sentiment_label TEXT,
    sentiment_score DOUBLE PRECISION,
    confidence      DOUBLE PRECISION,
    review_count    INTEGER,
    model_version   TEXT,
    date_computed   TEXT,
    PRIMARY KEY (hotel_id, aspect)
);

CREATE TABLE IF NOT EXISTS hotel_aspect_transformer (
    hotel_id        TEXT NOT NULL REFERENCES hotels(hotel_id),
    aspect          TEXT NOT NULL,
    sentiment_score DOUBLE PRECISION,
    sentiment_label TEXT,
    n_reviews       INTEGER,
    mean_conf       DOUBLE PRECISION,
    method          TEXT,
    PRIMARY KEY (hotel_id, aspect)
);

-- ============================================================
-- Gap 3 additions (2026-11-17): interactions + hotel_amenities
-- Import after the tables above:
--   \copy interactions FROM 'data/interactions_simulated.csv' WITH (FORMAT csv, HEADER true);
--   \copy hotel_amenities FROM 'data/hotel_amenities.csv' WITH (FORMAT csv, HEADER true);
-- (interactions rows are SIMULATED data for the CF component - see
--  scripts/generate_interactions.py; hotel_amenities is the normalized
--  form of the amenity columns on hotels - see scripts/build_hotel_amenities.py)
-- ============================================================

CREATE TABLE IF NOT EXISTS interactions (
    interaction_id   TEXT PRIMARY KEY,
    session_id       TEXT NOT NULL,
    hotel_id         TEXT NOT NULL REFERENCES hotels(hotel_id),
    interaction_type TEXT NOT NULL CHECK (interaction_type IN ('view', 'click', 'like', 'dislike', 'rating', 'bookmark')),
    rating           DOUBLE PRECISION CHECK (rating IS NULL OR (rating >= 1 AND rating <= 5)),
    timestamp        TEXT NOT NULL,
    source           TEXT NOT NULL CHECK (source IN ('simulated', 'real'))
);

CREATE TABLE IF NOT EXISTS hotel_amenities (
    hotel_id            TEXT NOT NULL REFERENCES hotels(hotel_id),
    amenity             TEXT NOT NULL,
    value               TEXT NOT NULL CHECK (value IN ('True', 'False', 'Unknown')),
    source_url          TEXT,
    date_checked        TEXT,
    verification_status TEXT,
    PRIMARY KEY (hotel_id, amenity)
);

-- Helpful indexes
CREATE INDEX IF NOT EXISTS idx_hotels_city ON hotels(city);
CREATE INDEX IF NOT EXISTS idx_hotels_type ON hotels(hotel_type);
CREATE INDEX IF NOT EXISTS idx_reviews_hotel ON hotel_reviews(hotel_id);
CREATE INDEX IF NOT EXISTS idx_interactions_hotel ON interactions(hotel_id);
CREATE INDEX IF NOT EXISTS idx_interactions_session ON interactions(session_id);
CREATE INDEX IF NOT EXISTS idx_amenities_hotel ON hotel_amenities(hotel_id);
