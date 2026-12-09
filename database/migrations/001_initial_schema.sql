-- SafeZone AI - Initial Normalized Database Schema
-- Compatible with PostgreSQL (Supabase) and SQLite (local development)

CREATE TABLE IF NOT EXISTS cameras (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    source_type VARCHAR(32) NOT NULL CHECK (source_type IN ('webcam', 'rtsp', 'video', 'demo')),
    source_uri VARCHAR(512) NOT NULL,
    location VARCHAR(160) DEFAULT '',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    status VARCHAR(32) NOT NULL DEFAULT 'offline',
    fps REAL NOT NULL DEFAULT 0.0,
    latency_ms REAL NOT NULL DEFAULT 0.0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS zones (
    id VARCHAR(64) PRIMARY KEY,
    camera_id VARCHAR(64) NOT NULL REFERENCES cameras(id) ON DELETE CASCADE,
    name VARCHAR(120) NOT NULL,
    severity VARCHAR(16) NOT NULL CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH')),
    is_restricted BOOLEAN NOT NULL DEFAULT TRUE,
    is_hazardous BOOLEAN NOT NULL DEFAULT FALSE,
    required_ppe_json TEXT NOT NULL DEFAULT '["helmet","vest"]',
    polygon_json TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_zones_camera_id ON zones(camera_id);

CREATE TABLE IF NOT EXISTS worker_sessions (
    id VARCHAR(64) PRIMARY KEY,
    camera_id VARCHAR(64) NOT NULL REFERENCES cameras(id) ON DELETE CASCADE,
    track_id INTEGER NOT NULL,
    first_seen_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    violation_count INTEGER NOT NULL DEFAULT 0,
    last_ppe_status VARCHAR(64) NOT NULL DEFAULT 'unknown',
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS idx_worker_sessions_camera_track ON worker_sessions(camera_id, track_id);

CREATE TABLE IF NOT EXISTS safety_rules (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    rule_type VARCHAR(64) NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    severity VARCHAR(16) NOT NULL DEFAULT 'MEDIUM',
    config_json TEXT NOT NULL DEFAULT '{}',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS detection_events (
    id VARCHAR(64) PRIMARY KEY,
    camera_id VARCHAR(64) NOT NULL REFERENCES cameras(id) ON DELETE CASCADE,
    worker_session_id VARCHAR(64) REFERENCES worker_sessions(id) ON DELETE SET NULL,
    zone_id VARCHAR(64) REFERENCES zones(id) ON DELETE SET NULL,
    event_type VARCHAR(64) NOT NULL,
    confidence REAL NOT NULL DEFAULT 0.0,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_detection_events_camera_time ON detection_events(camera_id, created_at);

CREATE TABLE IF NOT EXISTS incidents (
    id VARCHAR(64) PRIMARY KEY,
    camera_id VARCHAR(64) NOT NULL REFERENCES cameras(id) ON DELETE CASCADE,
    zone_id VARCHAR(64) REFERENCES zones(id) ON DELETE SET NULL,
    worker_track_id INTEGER,
    violation_type VARCHAR(120) NOT NULL,
    risk_level VARCHAR(16) NOT NULL CHECK (risk_level IN ('LOW', 'MEDIUM', 'HIGH')),
    risk_score REAL NOT NULL,
    confidence REAL NOT NULL DEFAULT 0.0,
    explanation TEXT NOT NULL,
    risk_breakdown_json TEXT NOT NULL DEFAULT '{}',
    recommended_action VARCHAR(255) NOT NULL DEFAULT 'Review safety compliance',
    evidence_image_path VARCHAR(512),
    evidence_video_path VARCHAR(512),
    status VARCHAR(32) NOT NULL DEFAULT 'New' CHECK (status IN ('New', 'Under Review', 'Resolved', 'False Positive')),
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    reviewer_notes TEXT DEFAULT '',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_incidents_status ON incidents(status);
CREATE INDEX IF NOT EXISTS idx_incidents_risk_level ON incidents(risk_level);
CREATE INDEX IF NOT EXISTS idx_incidents_created_at ON incidents(created_at);

CREATE TABLE IF NOT EXISTS application_settings (
    key VARCHAR(120) PRIMARY KEY,
    value_json TEXT NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
