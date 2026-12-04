CREATE TABLE IF NOT EXISTS crossing_events (
    id SERIAL PRIMARY KEY,
    vehicle_id INTEGER NOT NULL,
    vehicle_type VARCHAR(50) NOT NULL,
    color VARCHAR(50) NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    direction VARCHAR(10) NOT NULL CHECK (direction IN ('IN', 'OUT')),
    source_type VARCHAR(20) NOT NULL CHECK (source_type IN ('LIVE_CAMERA', 'TEST_VIDEO'))
);

CREATE INDEX IF NOT EXISTS idx_crossing_events_timestamp
    ON crossing_events (timestamp DESC);
