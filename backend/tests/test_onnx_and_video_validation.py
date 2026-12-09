from pathlib import Path
from unittest.mock import MagicMock, patch
import cv2
import numpy as np
from fastapi.testclient import TestClient
from app.main import app
from app.vision.capture import VideoCaptureManager
from app.vision.detector import ONNXDetectionAdapter, create_detection_adapter


def _write_test_mp4(path: Path, num_frames: int = 8) -> None:
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), fourcc, 10.0, (320, 180))
    assert writer.isOpened()
    for i in range(num_frames):
        frame = np.full((180, 320, 3), 24, dtype=np.uint8)
        cv2.rectangle(frame, (40 + i * 10, 40), (90 + i * 10, 150), (0, 200, 120), -1)
        writer.write(frame)
    writer.release()


def test_mp4_video_capture_and_looping(tmp_path: Path):
    mp4_path = tmp_path / "sample_floor.mp4"
    _write_test_mp4(mp4_path, num_frames=5)

    cap = VideoCaptureManager("video", str(mp4_path), width=640, height=360)
    assert cap.open() is True
    # Read more frames than video length to verify graceful looping
    for _ in range(8):
        ok, frame = cap.read_frame()
        assert ok is True
        assert frame is not None
        assert frame.shape == (360, 640, 3)
    cap.release()


def test_mp4_upload_and_monitoring_lifecycle(tmp_path: Path):
    mp4_path = tmp_path / "upload_test.mp4"
    _write_test_mp4(mp4_path, num_frames=6)

    with TestClient(app) as client:
        login_res = client.post("/api/auth/login", json={"username": "admin", "password": "safezone-admin"})
        assert login_res.status_code == 200
        headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

        with mp4_path.open("rb") as f:
            up_res = client.post(
                "/api/cameras/upload",
                data={"name": "Uploaded MP4 Test", "location": "Test Bay"},
                files={"file": ("upload_test.mp4", f, "video/mp4")},
                headers=headers,
            )
        assert up_res.status_code == 201
        cam_id = up_res.json()["id"]
        assert up_res.json()["source_type"] == "video"

        snap = client.get(f"/api/monitoring/snapshot/{cam_id}")
        assert snap.status_code == 200
        assert snap.headers["content-type"] == "image/jpeg"

        assert client.post("/api/monitoring/start", json={"camera_id": cam_id}).status_code == 200
        assert client.post("/api/monitoring/stop", json={"camera_id": cam_id}).status_code == 200
        assert client.delete(f"/api/cameras/{cam_id}", headers=headers).status_code == 204


def test_onnx_adapter_pre_and_post_processing(tmp_path: Path):
    fake_onnx = tmp_path / "ppe_test.onnx"
    fake_onnx.write_bytes(b"mock-onnx-header")

    # Build a synthetic YOLO output tensor: shape (1, 11, 20) -> 4 bbox coords + 7 classes, 20 anchors
    preds = np.zeros((1, 11, 20), dtype=np.float32)
    # Detection 0: helmet (class 0) at center (320, 120), size (60, 40), conf 0.88
    preds[0, 0:4, 0] = [320.0, 120.0, 60.0, 40.0]
    preds[0, 4 + 0, 0] = 0.88
    # Detection 1: low-confidence person (class 4), conf 0.20 (should be filtered out at 0.45)
    preds[0, 0:4, 1] = [100.0, 200.0, 50.0, 120.0]
    preds[0, 4 + 4, 1] = 0.20

    mock_input = MagicMock()
    mock_input.name = "images"
    mock_session = MagicMock()
    mock_session.get_inputs.return_value = [mock_input]
    mock_session.run.return_value = [preds]

    with patch("onnxruntime.InferenceSession", return_value=mock_session):
        adapter = create_detection_adapter("onnx", fake_onnx)
        assert isinstance(adapter, ONNXDetectionAdapter)
        assert adapter.is_demo is False

        frame = np.zeros((360, 640, 3), dtype=np.uint8)
        detections, latency_ms = adapter.detect(frame, conf_threshold=0.45)
        assert latency_ms >= 0.0
        assert len(detections) == 1
        assert detections[0].label == "helmet"
        assert detections[0].confidence >= 0.85
