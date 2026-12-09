# SafeZone AI — System Architecture

## Overview

SafeZone AI is structured as a modular, CPU-first real-time computer vision platform with clear separation between video ingestion, AI inference, contextual risk intelligence, persistence, and the React operations dashboard.

## Core Pipeline

1. **Video Capture (`backend/app/vision/capture.py`)**: Reads frames from local webcams, RTSP/HTTP CCTV streams, uploaded video files, or the built-in synthetic Demo Mode. Maintains a bounded ring buffer (`collections.deque`) for pre-incident video clip generation.
2. **Detection Adapter (`backend/app/vision/detector.py`)**: Pluggable interface supporting:
   - `ONNXDetectionAdapter` (CPU-friendly `onnxruntime` inference)
   - `UltralyticsDetectionAdapter` (PyTorch `.pt` YOLO inference)
   - `DemoDetectionAdapter` (explicitly labelled test/demo mode)
   A single shared detector instance is reused across camera workers to keep memory usage low.
3. **Anonymous Worker Tracker (`backend/app/vision/tracker.py`)**: ByteTrack-inspired IoU tracker assigning temporary anonymous `track_id`s and associating `helmet`/`vest` detections to worker bounding boxes without facial recognition or biometrics.
4. **Zone Monitor (`backend/app/vision/zones.py`)**: Ray-casting point-in-polygon evaluation in normalized coordinates `[0..1]`, emitting entry/exit events and per-zone PPE requirements.
5. **Near-Miss Radar (`backend/app/vision/near_miss_radar.py`)**: Evaluates weighted risk across missing PPE, restricted/hazardous zone entry, violation duration, repeat offenses, and temporally smoothed 2D image-space worker–vehicle proximity.
6. **Incident Verifier (`backend/app/vision/verifier.py`)**: Multi-frame state machine (`Detection` → `Suspected` → `Confirmed`) with configurable cooldowns to prevent duplicate alert storms.
7. **Evidence & Persistence (`backend/app/services/evidence_service.py`)**: Blurs worker head/face regions by default before writing JPEG/MP4 evidence, and persists normalized records to SQLite (local default) or Supabase PostgreSQL.
