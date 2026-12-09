# SafeZone AI — REST & WebSocket API Reference

## Authentication
- `POST /api/auth/login` — Authenticate with `username` and `password`, returns JWT bearer token and role (`admin` or `viewer`).
- `GET /api/auth/me` — Returns current authenticated user context.

## Health
- `GET /api/health` — Returns application status, active database mode (`sqlite_local` or `supabase_postgres`), vision mode, and active camera count.

## Cameras
- `GET /api/cameras` — List all configured cameras.
- `POST /api/cameras` *(Admin)* — Register a new webcam, RTSP, video, or demo camera.
- `POST /api/cameras/upload` *(Admin)* — Upload a `.mp4`, `.avi`, `.mkv`, or `.mov` video file (validated extension & size limit).
- `GET /api/cameras/{camera_id}` — Get camera details.
- `DELETE /api/cameras/{camera_id}` *(Admin)* — Stop and delete a camera.

## Monitoring
- `POST /api/monitoring/start` — Start monitoring a specific `camera_id` or all active cameras.
- `POST /api/monitoring/stop` — Stop monitoring a specific `camera_id` or all cameras.
- `GET /api/monitoring/status` — Get live telemetry for active camera workers.
- `GET /api/monitoring/stream/{camera_id}` — Annotated MJPEG live video stream.
- `GET /api/monitoring/snapshot/{camera_id}` — Single JPEG frame for zone polygon configuration.

## Zones
- `GET /api/zones` — List configured polygon zones (optional `?camera_id=`).
- `POST /api/zones` *(Admin)* — Create a polygon zone with severity and required PPE.
- `PUT /api/zones/{zone_id}` *(Admin)* — Update zone properties or polygon.
- `DELETE /api/zones/{zone_id}` *(Admin)* — Delete a zone.

## Incidents
- `GET /api/incidents` — List incidents with `search`, `risk_level`, `status`, and `sort_by` filters.
- `GET /api/incidents/{incident_id}` — Get incident details and Near-Miss Radar breakdown.
- `PATCH /api/incidents/{incident_id}` *(Admin)* — Update incident status (`New`, `Under Review`, `Resolved`, `False Positive`) and reviewer notes.
- `GET /api/incidents/{incident_id}/evidence?kind=image|video` *(Authenticated)* — Stream face-blurred evidence JPEG or MP4.
- `GET /api/incidents/export/csv` *(Authenticated)* — Download incidents report as CSV.

## Analytics & Settings
- `GET /api/analytics/overview` — KPIs and risk distribution.
- `GET /api/analytics/trends` — Daily incident counts by risk level.
- `GET /api/analytics/violations` — Violation breakdown, zone counts, repeat sessions, camera performance.
- `GET /api/settings` — Read runtime configuration and DB/model status.
- `PUT /api/settings` *(Admin)* — Update thresholds, frame skip, retention, and Near-Miss Radar weights.

## WebSocket
- `WS /ws/live` — Streams structured JSON messages:
  - `telemetry`: per-camera FPS, latency, compliance rate, and active worker tracking states.
  - `new_incident`: real-time confirmed incident notifications.
  - `camera_status`: online/offline/error transitions.
