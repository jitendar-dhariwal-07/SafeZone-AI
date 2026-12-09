from pathlib import Path
import numpy as np
from app.vision.capture import VideoCaptureManager
from app.vision.detector import DemoDetectionAdapter, create_detection_adapter
from app.vision.renderer import annotate_frame, blur_faces_in_frame
from app.vision.tracker import WorkerTracker
from app.vision.types import BoundingBox, Detection, FrameTelemetry


def test_demo_capture_and_ring_buffer():
    cap = VideoCaptureManager(source_type="demo", source_uri="demo://test", width=320, height=180, buffer_size=12)
    assert cap.open() is True
    for _ in range(5):
        ok, frame = cap.read_frame()
        assert ok is True
        assert frame is not None
        assert frame.shape == (180, 320, 3)
    assert len(cap.get_buffered_frames()) == 5
    cap.release()


def test_detector_factory_falls_back_to_demo_when_weights_missing():
    adapter = create_detection_adapter("auto", Path("models/nonexistent.pt"))
    assert adapter.is_demo is True
    assert adapter.mode_name == "demo"


def test_worker_tracking_and_ppe_association():
    tracker = WorkerTracker(iou_threshold=0.25, max_missing_frames=3)
    frame1_dets = [
        Detection("person", 0.95, BoundingBox(100, 100, 160, 240)),
        Detection("helmet", 0.90, BoundingBox(112, 94, 148, 122)),
        Detection("vest", 0.88, BoundingBox(108, 140, 152, 195)),
    ]
    workers, vehicles = tracker.update(frame1_dets)
    assert len(workers) == 1
    assert len(vehicles) == 0
    tid = workers[0].track_id
    assert workers[0].has_helmet is True
    assert workers[0].has_vest is True

    # Temporary occlusion for 1 frame
    workers_empty, _ = tracker.update([])
    assert len(workers_empty) == 0

    # Reappears slightly shifted -> keeps same tracking ID
    frame3_dets = [
        Detection("person", 0.93, BoundingBox(106, 102, 166, 242)),
        Detection("no_helmet", 0.85, BoundingBox(118, 96, 154, 124)),
    ]
    workers_reappeared, _ = tracker.update(frame3_dets)
    assert len(workers_reappeared) == 1
    assert workers_reappeared[0].track_id == tid
    assert workers_reappeared[0].has_helmet is False
    assert workers_reappeared[0].has_vest is False


def test_renderer_and_face_blur():
    adapter = DemoDetectionAdapter()
    frame = np.zeros((360, 640, 3), dtype=np.uint8)
    dets, latency = adapter.detect(frame)
    tracker = WorkerTracker()
    workers, vehicles = tracker.update(dets)
    telemetry = FrameTelemetry(
        camera_id="cam-demo-01",
        fps=24.0,
        inference_latency_ms=latency,
        resolution="640x360",
        active_workers=len(workers),
        compliant_workers=1,
        compliance_rate=50.0,
        vision_mode="demo",
        is_demo=True,
        timestamp="2026-12-07T00:00:00Z",
    )
    annotated = annotate_frame(frame, workers, vehicles, [], telemetry)
    assert annotated.shape == frame.shape
    blurred = blur_faces_in_frame(frame, workers)
    assert blurred.shape == frame.shape
