from abc import ABC, abstractmethod
import math
from pathlib import Path
import time
from typing import Dict, List, Optional, Tuple
import cv2
import numpy as np
from app.core.logging import logger
from app.vision.types import BoundingBox, Detection

# Standard PPE + industrial class mapping (customizable via model metadata)
DEFAULT_PPE_CLASSES: Dict[int, str] = {
    0: "helmet",
    1: "no_helmet",
    2: "vest",
    3: "no_vest",
    4: "person",
    5: "forklift",
    6: "machinery",
}


class BaseDetectionAdapter(ABC):
    mode_name: str = "base"
    is_demo: bool = False

    @abstractmethod
    def detect(self, frame: np.ndarray, conf_threshold: float = 0.45) -> Tuple[List[Detection], float]:
        """Returns (detections, inference_latency_ms)."""
        raise NotImplementedError


class DemoDetectionAdapter(BaseDetectionAdapter):
    """Explicitly labelled demo/test detector synchronized with the synthetic demo scene."""

    mode_name = "demo"
    is_demo = True

    def __init__(self) -> None:
        self._start = time.monotonic()

    def detect(self, frame: np.ndarray, conf_threshold: float = 0.45) -> Tuple[List[Detection], float]:
        t0 = time.perf_counter()
        t = time.monotonic() - self._start

        w1_x = 120 + 70 * math.sin(t * 0.7)
        w1_y = 140
        w2_x = 370 + 95 * math.sin(t * 0.55)
        w2_y = 155
        f_x = 470 + 45 * math.cos(t * 0.6)
        f_y = 210

        detections = [
            Detection("person", 0.94, BoundingBox(w1_x, w1_y - 24, w1_x + 48, w1_y + 115)),
            Detection("helmet", 0.91, BoundingBox(w1_x + 6, w1_y - 28, w1_x + 42, w1_y - 2)),
            Detection("vest", 0.89, BoundingBox(w1_x + 4, w1_y + 18, w1_x + 44, w1_y + 70)),
            Detection("person", 0.92, BoundingBox(w2_x, w2_y - 24, w2_x + 48, w2_y + 115)),
            Detection("no_helmet", 0.88, BoundingBox(w2_x + 6, w2_y - 26, w2_x + 42, w2_y - 2)),
            Detection("no_vest", 0.84, BoundingBox(w2_x + 4, w2_y + 18, w2_x + 44, w2_y + 70)),
            Detection("forklift", 0.90, BoundingBox(f_x - 18, f_y, f_x + 95, f_y + 70)),
        ]
        filtered = [d for d in detections if d.confidence >= conf_threshold]
        latency_ms = (time.perf_counter() - t0) * 1000.0
        return filtered, round(latency_ms, 2)


class ONNXDetectionAdapter(BaseDetectionAdapter):
    """Lightweight CPU-friendly ONNX Runtime YOLO detector."""

    mode_name = "onnx"
    is_demo = False

    def __init__(self, model_path: Path, class_map: Optional[Dict[int, str]] = None, input_size: int = 640) -> None:
        import onnxruntime as ort

        self.model_path = model_path
        self.class_map = class_map or DEFAULT_PPE_CLASSES
        self.input_size = input_size
        self.session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
        self.input_name = self.session.get_inputs()[0].name
        logger.info("Loaded ONNX PPE model from %s", model_path)

    def detect(self, frame: np.ndarray, conf_threshold: float = 0.45) -> Tuple[List[Detection], float]:
        t0 = time.perf_counter()
        h, w = frame.shape[:2]
        resized = cv2.resize(frame, (self.input_size, self.input_size))
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        blob = np.transpose(rgb, (2, 0, 1))[None, ...]

        outputs = self.session.run(None, {self.input_name: blob})
        preds = np.squeeze(outputs[0])
        if preds.ndim == 2 and preds.shape[0] < preds.shape[1]:
            preds = preds.T

        boxes: List[List[int]] = []
        scores: List[float] = []
        class_ids: List[int] = []
        scale_x = w / float(self.input_size)
        scale_y = h / float(self.input_size)

        for row in preds:
            if len(row) < 5:
                continue
            class_scores = row[4:]
            cid = int(np.argmax(class_scores))
            conf = float(class_scores[cid])
            if conf < conf_threshold:
                continue
            cx, cy, bw, bh = row[:4]
            x1 = int((cx - bw / 2.0) * scale_x)
            y1 = int((cy - bh / 2.0) * scale_y)
            boxes.append([x1, y1, int(bw * scale_x), int(bh * scale_y)])
            scores.append(conf)
            class_ids.append(cid)

        detections: List[Detection] = []
        if boxes:
            indices = cv2.dnn.NMSBoxes(boxes, scores, conf_threshold, 0.45)
            for idx in np.array(indices).flatten():
                bx, by, bw, bh = boxes[int(idx)]
                cid = class_ids[int(idx)]
                label = self.class_map.get(cid, f"class_{cid}")
                detections.append(
                    Detection(
                        label=label,
                        confidence=round(scores[int(idx)], 3),
                        bbox=BoundingBox(float(bx), float(by), float(bx + bw), float(by + bh)),
                    )
                )

        latency_ms = (time.perf_counter() - t0) * 1000.0
        return detections, round(latency_ms, 2)


class UltralyticsDetectionAdapter(BaseDetectionAdapter):
    """Ultralytics YOLO (.pt) detector adapter (requires ultralytics installed)."""

    mode_name = "yolo"
    is_demo = False

    def __init__(self, model_path: Path) -> None:
        from ultralytics import YOLO

        self.model_path = model_path
        self.model = YOLO(str(model_path))
        logger.info("Loaded Ultralytics YOLO model from %s", model_path)

    def detect(self, frame: np.ndarray, conf_threshold: float = 0.45) -> Tuple[List[Detection], float]:
        t0 = time.perf_counter()
        results = self.model.predict(frame, conf=conf_threshold, verbose=False, device="cpu")
        detections: List[Detection] = []
        for res in results:
            names = res.names or DEFAULT_PPE_CLASSES
            for box in res.boxes:
                cid = int(box.cls[0])
                conf = float(box.conf[0])
                x1, y1, x2, y2 = [float(v) for v in box.xyxy[0].tolist()]
                raw_label = str(names.get(cid, f"class_{cid}")).lower().replace(" ", "_")
                detections.append(Detection(label=raw_label, confidence=round(conf, 3), bbox=BoundingBox(x1, y1, x2, y2)))
        latency_ms = (time.perf_counter() - t0) * 1000.0
        return detections, round(latency_ms, 2)


def create_detection_adapter(vision_mode: str, model_path: Path) -> BaseDetectionAdapter:
    mode = vision_mode.lower().strip()
    if mode == "demo":
        return DemoDetectionAdapter()

    if model_path.exists():
        suffix = model_path.suffix.lower()
        if suffix == ".onnx" and mode in ("auto", "onnx"):
            return ONNXDetectionAdapter(model_path)
        if suffix == ".pt" and mode in ("auto", "yolo"):
            try:
                return UltralyticsDetectionAdapter(model_path)
            except ImportError:
                logger.warning("Ultralytics not installed; falling back to Demo Mode.")
                return DemoDetectionAdapter()

    if mode in ("yolo", "onnx"):
        logger.warning("Configured model %s not found; falling back to explicit Demo Mode.", model_path)
    else:
        logger.info("No custom PPE model weights at %s; using explicit Demo Mode.", model_path)
    return DemoDetectionAdapter()
