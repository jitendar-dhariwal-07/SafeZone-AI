# SafeZone AI

**Real-Time Industrial Safety Monitoring & Context-Aware Risk Intelligence System**

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688)
![React](https://img.shields.io/badge/React-TypeScript-61dafb)
![OpenCV](https://img.shields.io/badge/OpenCV-CPU--First-5C3EE8)
![License](https://img.shields.io/badge/License-MIT-green)

---

## The Real-World Problem

Every year, thousands of preventable injuries occur in manufacturing plants, construction sites, and warehouses—not because safety rules don't exist, but because human supervisors cannot watch every camera feed continuously. A worker stepping into an active forklift lane without a helmet can turn into a severe accident in seconds.

## Why SafeZone AI Is Needed

Most basic computer vision demos only draw a box around a missing helmet and stop there. **SafeZone AI** goes further: it connects **PPE detection**, **anonymous worker tracking**, **polygon restricted zones**, and **vehicle proximity** into an explainable **Near-Miss Radar** that distinguishes isolated minor slips from urgent, multi-factor hazards.

---

## Project Overview

SafeZone AI is a full-stack, CPU-friendly industrial safety monitoring platform built with **FastAPI**, **OpenCV / ONNX Runtime / Ultralytics YOLO**, **SQLAlchemy (SQLite / Supabase PostgreSQL)**, and a **React + TypeScript + Tailwind CSS** operations dashboard.

### Key Features

| Feature | Description |
| :--- | :--- |
| **Live Multi-Source Capture** | Supports local webcams, RTSP/HTTP CCTV streams, uploaded video files, and an explicit Demo Mode |
| **Configurable PPE Adapter** | Supports custom `.onnx` and `.pt` YOLO PPE weights without faking generic COCO detections |
| **Anonymous Worker Tracking** | ByteTrack-inspired IoU tracker with temporary occlusion handling (zero facial recognition) |
| **Polygon Restricted Zones** | Interactive SVG polygon editor on camera frames with per-zone severity and PPE rules |
| **Near-Miss Radar** | Context-aware weighted risk scoring (`LOW`, `MEDIUM`, `HIGH`) with explainable breakdowns |
| **Incident Verification** | Multi-frame confirmation (`Detection` → `Suspected` → `Confirmed`) + cooldowns |
| **Privacy-First Evidence** | Automatic face blurring on stored evidence snapshots/clips + configurable retention |
| **Real-Time Dashboard** | Dark industrial SaaS UI with live MJPEG streams, WebSocket telemetry, Recharts analytics, and CSV export |

---

## Signature Feature: Near-Miss Radar

Instead of treating every violation equally, **Near-Miss Radar** evaluates the full context around each tracked worker:

- **Violation Type**: Missing helmet, missing high-visibility vest, or zone-specific PPE non-compliance.
- **Zone Severity**: Entry into configured `LOW` / `MEDIUM` / `HIGH` restricted or hazardous polygons.
- **Worker–Vehicle Proximity**: Temporally smoothed 2D image-space proximity between tracked workers and detected forklifts/machinery *(documented as an image-space heuristic, not calibrated physical distance)*.
- **Duration & Repeat Offenses**: Escalates risk when violations persist across frames or repeat for the same anonymous session ID.

Example output:
> **Worker ID #02** — Missing safety helmet + Entered restricted zone (CNC Machinery Perimeter) + Near moving forklift (`92px` image-space).  
> **Risk Classification:** `HIGH` (Score: `95.0 / 100`) · **Recommended Action:** Immediate safety inspection & operator alert.

---

## System Architecture

```mermaid
flowchart LR
    A["Camera / RTSP / Video / Demo"] --> B["VideoCaptureManager (OpenCV + Ring Buffer)"]
    B --> C["DetectionAdapter (ONNX / YOLO / Demo)"]
    C --> D["WorkerTracker (Anonymous IDs + PPE Assoc.)"]
    D --> E["ZoneMonitor (Polygon Entry/Exit)"]
    D --> F["NearMissRadar (Context Risk Scoring)"]
    E --> F
    F --> G["IncidentVerifier (Multi-Frame + Cooldown)"]
    G --> H["Evidence Service (Face Blur + JPEG/MP4)"]
    G --> I["SQLite / Supabase PostgreSQL"]
    B --> J["FastAPI MJPEG Stream"]
    F --> K["WebSocket /ws/live"]
    I --> L["React + TypeScript Dashboard"]
    J --> L
    K --> L
```

---

## Technology Stack

- **Computer Vision & AI**: Python, OpenCV, ONNX Runtime, Ultralytics YOLO (optional `.pt`), NumPy
- **Backend**: FastAPI, Uvicorn, Pydantic v2, WebSockets, SQLAlchemy 2.x, python-jose (JWT)
- **Frontend**: React, TypeScript, Vite, Tailwind CSS v4, Recharts, Lucide React
- **Database**: SQLite (local default fallback) or Supabase PostgreSQL (`DATABASE_URL`)
- **Testing**: Pytest, HTTPX, Vitest, React Testing Library

---

## Project Folder Structure

```text
SafeZone-AI/
├── backend/
│   ├── app/
│   │   ├── api/            # REST routers (auth, cameras, monitoring, zones, incidents, analytics, settings)
│   │   ├── core/           # Config (.env), logging, JWT/RBAC security
│   │   ├── database/       # SQLAlchemy session & demo seed initializer
│   │   ├── models/         # ORM entities
│   │   ├── schemas/        # Pydantic v2 schemas
│   │   ├── services/       # Monitoring orchestrator, evidence writer, settings service
│   │   ├── vision/         # Capture, DetectionAdapter, Tracker, ZoneMonitor, NearMissRadar, Verifier
│   │   ├── websocket/      # WebSocket connection manager
│   │   └── main.py         # FastAPI entrypoint
│   ├── tests/              # Pytest unit & integration tests
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/               # React + TypeScript + Vite + Tailwind CSS dashboard
├── database/migrations/    # SQL schema & clearly labelled demo seed scripts
├── docs/                   # Architecture, API reference, and Model Setup guide
├── models/                 # Custom PPE model weights directory (gitignored)
├── sample_data/            # Local test videos & uploads (gitignored)
├── scripts/                # CPU benchmark script
├── .env.example
├── .gitignore
├── LICENSE
└── README.md
```

---

## Screenshots & Demo Placeholders

> *Note: Replace these placeholders with actual captured screenshots once you run the dashboard locally.*

- `[Placeholder: Dashboard Overview — KPIs, Incident Trends, and Risk Distribution]`
- `[Placeholder: Live Monitoring — Annotated Feed with Tracking IDs & Near-Miss Radar Alerts]`
- `[Placeholder: Zone Configuration — Interactive Polygon Drawing Canvas]`
- `[Placeholder: Incident Details — Face-Blurred Evidence & Risk Score Breakdown]`

---

## Installation Instructions (Windows)

### 1. Clone & Configure Environment

```powershell
git clone <your-repo-url>
cd "Safezone AI"
copy .env.example .env
```

### 2. Python Virtual Environment & Backend Setup

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r backend\requirements.txt
```

### 3. Frontend Installation

```powershell
cd frontend
npm install
cd ..
```

### 4. Start Backend & Frontend

Terminal 1 (Backend):
```powershell
cd backend
..\.venv\Scripts\uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2 (Frontend):
```powershell
cd frontend
npm run dev
```

Open `http://localhost:5173` in your browser.
Default local dev credentials (configurable in `.env`):
- **Admin**: `admin` / `safezone-admin`
- **Viewer**: `viewer` / `safezone-viewer`

---

## Model Weight Setup

By default, if no custom PPE weights are present at `PPE_MODEL_PATH`, SafeZone AI runs in an **explicitly labelled Demo Mode** so you can verify the entire pipeline without misrepresenting generic COCO detections as PPE compliance.

To enable real PPE inference, see [docs/model_setup.md](docs/model_setup.md).

---

## Camera & Supabase Configuration

- **Cameras**: Add webcams (`0`, `1`), RTSP URLs, or upload `.mp4`/`.avi`/`.mkv`/`.mov` files from the **Settings** page.
- **Supabase PostgreSQL**: Set `DATABASE_URL=postgresql://...` in `.env` and install `psycopg2-binary`. Leave `DATABASE_URL` empty to use local SQLite (`./safezone.db`) automatically.

---

## API Documentation

Interactive Swagger docs are available at `http://127.0.0.1:8000/docs` when the backend is running. See [docs/api.md](docs/api.md) for the full endpoint summary.

---

## Testing Instructions

### Backend & Computer Vision Tests (Pytest)
```powershell
cd backend
..\.venv\Scripts\pytest -v
```
*Observed result on local environment: 10 passed.*

### Frontend Tests (Vitest)
```powershell
cd frontend
npm test
```
*Observed result on local environment: 4 passed.*

## Current Integration Status

- Live FastAPI health, REST CRUD, demo capture, MJPEG snapshots, WebSocket telemetry, SQLite persistence, analytics, and settings were exercised locally.
- No `.pt` or `.onnx` PPE model weights are bundled in this workspace. The application explicitly uses Demo Mode instead of pretending generic detections are PPE detections.
- Physical webcam/RTSP and real PPE inference require suitable hardware and compatible PPE weights. Worker tracking, zone evaluation, and Near-Miss risk logic are implemented and tested with synthetic/demo frames but are not proof of real-world detection accuracy.
- Incident evidence and CSV export require bearer authentication. Camera source URIs are redacted from API responses.

---

## Performance Benchmarking

Run the local CPU pipeline benchmark:
```powershell
.venv\Scripts\python scripts\benchmark.py
```

Observed local benchmark (100 frames at `640x360` using the synthetic Demo pipeline on Windows):
- **Total time**: `0.30s` (`336.2 FPS` pipeline/tracking/risk overhead)
- **Process RSS memory**: `100.9 MB`

*Note: Real `.onnx` or `.pt` YOLO inference FPS depends on your CPU and chosen model size; configure `FRAME_SKIP` and `PROCESS_WIDTH`/`PROCESS_HEIGHT` in `.env` or Settings to tune CPU load.*

---

## Known Limitations

- Image-space worker–vehicle proximity (`px`) is a 2D visual heuristic and does not equal calibrated 3D physical distance.
- Generic COCO weights do not detect safety helmets or vests; custom PPE weights are required for live PPE inference.
- Complex human actions (e.g., falling, fighting, unsafe lifting) are intentionally not claimed without a validated action model.

## Privacy & Security Considerations

- **No facial recognition or biometric storage**: Workers receive temporary anonymous session tracking IDs only.
- **Default face blurring**: Head/face regions are blurred before saving evidence snapshots and clips.
- **Role-based access control**: JWT authentication restricts camera/zone/settings/incident mutations to `admin` users.
- **Secrets management**: Camera credentials and DB URLs stay in `.env` and are never sent to the frontend.

## Future Enhancements

- Multi-camera cross-tracking calibration and homography-based physical distance estimation.
- Optional ONNX quantized INT8 PPE models for higher CPU throughput.
- Automated email/Slack/webhook alert dispatchers.

## Contribution Guidelines

1. Fork the repository and create a feature branch.
2. Add tests for any new backend, vision, or frontend behavior.
3. Ensure `pytest -v`, `npm test`, and `npm run build` pass before opening a pull request.

## License

This project is licensed under the [MIT License](LICENSE).
