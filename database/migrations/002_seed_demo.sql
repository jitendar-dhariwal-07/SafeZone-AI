-- SafeZone AI - Clearly Labelled Demo Seed Data
-- Only loaded for initial local demo setup; incidents are marked is_demo = TRUE.

INSERT OR IGNORE INTO cameras (id, name, source_type, source_uri, location, is_active, status)
VALUES
    ('cam-demo-01', 'Assembly Bay A (Demo Feed)', 'demo', 'demo://assembly-bay-a', 'Factory Floor - North', 1, 'offline'),
    ('cam-demo-02', 'Forklift Corridor B (Demo Feed)', 'demo', 'demo://forklift-corridor-b', 'Warehouse Logistics', 1, 'offline');

INSERT OR IGNORE INTO zones (id, camera_id, name, severity, is_restricted, is_hazardous, required_ppe_json, polygon_json)
VALUES
    ('zone-machinery-01', 'cam-demo-01', 'CNC Machinery Perimeter', 'HIGH', 1, 1, '["helmet","vest"]', '[[0.55,0.35],[0.95,0.35],[0.95,0.92],[0.55,0.92]]'),
    ('zone-forklift-01', 'cam-demo-02', 'Active Forklift Lane', 'HIGH', 1, 1, '["helmet","vest"]', '[[0.15,0.45],[0.85,0.45],[0.85,0.95],[0.15,0.95]]');

INSERT OR IGNORE INTO safety_rules (id, name, rule_type, description, enabled, severity, config_json)
VALUES
    ('rule-missing-helmet', 'Mandatory Safety Helmet', 'missing_ppe', 'Triggers when a tracked worker lacks a detected safety helmet.', 1, 'MEDIUM', '{"ppe":"helmet"}'),
    ('rule-missing-vest', 'Mandatory High-Vis Vest', 'missing_ppe', 'Triggers when a tracked worker lacks a detected high-visibility vest.', 1, 'LOW', '{"ppe":"vest"}'),
    ('rule-restricted-zone', 'Restricted Zone Entry', 'restricted_zone', 'Triggers when a worker enters a configured restricted or hazardous polygon.', 1, 'HIGH', '{}'),
    ('rule-vehicle-proximity', 'Worker-Vehicle Proximity', 'vehicle_proximity', 'Triggers when a worker is within warning distance of a forklift or vehicle.', 1, 'HIGH', '{"warning_px":140}'),
    ('rule-repeat-violation', 'Repeated Violation Escalation', 'repeat_violation', 'Escalates risk when the same tracking ID accumulates multiple violations.', 1, 'MEDIUM', '{"threshold":2}');
