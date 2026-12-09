from collections import deque
import math
import time
from typing import Deque, Optional, Tuple
import cv2
import numpy as np
from app.core.logging import logger


class VideoCaptureManager:
    """Manages webcam, RTSP, uploaded video, and synthetic demo frame capture."""

    def __init__(
        self,
        source_type: str,
        source_uri: str,
        width: int = 640,
        height: int = 360,
        buffer_size: int = 90,
    ) -> None:
        self.source_type = source_type
        self.source_uri = source_uri
        self.width = width
        self.height = height
        self.cap: Optional[cv2.VideoCapture] = None
        self.frame_buffer: Deque[np.ndarray] = deque(maxlen=max(10, buffer_size))
        self.frame_index = 0
        self.connected = False
        self.last_error: Optional[str] = None
        self._start_time = time.monotonic()

    def open(self) -> bool:
        if self.source_type == "demo":
            self.connected = True
            self.last_error = None
            return True

        try:
            src: int | str = int(self.source_uri) if self.source_type == "webcam" else self.source_uri
            self.cap = cv2.VideoCapture(src)
            if not self.cap.isOpened():
                self.connected = False
                self.last_error = f"Unable to open {self.source_type} source: {self.source_uri}"
                logger.warning(self.last_error)
                return False
            self.connected = True
            self.last_error = None
            return True
        except Exception as exc:
            self.connected = False
            self.last_error = str(exc)
            logger.error("Failed to open capture %s: %s", self.source_uri, exc)
            return False

    def read_frame(self) -> Tuple[bool, Optional[np.ndarray]]:
        self.frame_index += 1
        if self.source_type == "demo":
            frame = self._generate_demo_frame()
            self.frame_buffer.append(frame.copy())
            return True, frame

        if self.cap is None or not self.cap.isOpened():
            if not self.open():
                return False, None

        assert self.cap is not None
        ok, frame = self.cap.read()
        if not ok or frame is None:
            if self.source_type == "video":
                # Loop uploaded/sample video gracefully for continuous monitoring
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ok, frame = self.cap.read()
            if not ok or frame is None:
                self.connected = False
                self.last_error = "Camera stream disconnected or frame read failed"
                return False, None

        resized = cv2.resize(frame, (self.width, self.height), interpolation=cv2.INTER_AREA)
        self.connected = True
        self.last_error = None
        self.frame_buffer.append(resized.copy())
        return True, resized

    def _generate_demo_frame(self) -> np.ndarray:
        """Generates a clean industrial floor test frame for Demo Mode."""
        frame = np.full((self.height, self.width, 3), (22, 26, 34), dtype=np.uint8)
        # Floor grid lines
        for x in range(0, self.width, 40):
            cv2.line(frame, (x, 0), (x, self.height), (32, 38, 48), 1)
        for y in range(0, self.height, 40):
            cv2.line(frame, (0, y), (self.width, y), (32, 38, 48), 1)

        t = time.monotonic() - self._start_time
        # Simulated Worker 1 (compliant, walking horizontally)
        w1_x = int(120 + 70 * math.sin(t * 0.7))
        w1_y = 140
        cv2.rectangle(frame, (w1_x, w1_y), (w1_x + 48, w1_y + 115), (65, 115, 160), -1)
        cv2.circle(frame, (w1_x + 24, w1_y - 10), 14, (210, 180, 150), -1)
        cv2.ellipse(frame, (w1_x + 24, w1_y - 16), (16, 9), 0, 180, 360, (0, 200, 255), -1)  # helmet
        cv2.rectangle(frame, (w1_x + 6, w1_y + 20), (w1_x + 42, w1_y + 68), (0, 210, 120), -1)  # vest

        # Simulated Worker 2 (moves toward machinery zone & forklift, missing helmet periodically)
        w2_x = int(370 + 95 * math.sin(t * 0.55))
        w2_y = 155
        cv2.rectangle(frame, (w2_x, w2_y), (w2_x + 48, w2_y + 115), (90, 95, 110), -1)
        cv2.circle(frame, (w2_x + 24, w2_y - 10), 14, (205, 175, 145), -1)

        # Simulated Forklift moving vertically/horizontally
        f_x = int(470 + 45 * math.cos(t * 0.6))
        f_y = 210
        cv2.rectangle(frame, (f_x, f_y), (f_x + 95, f_y + 70), (0, 165, 255), -1)
        cv2.rectangle(frame, (f_x - 18, f_y + 48), (f_x, f_y + 56), (180, 185, 195), -1)
        cv2.putText(frame, "FORKLIFT", (f_x + 8, f_y + 40), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (15, 15, 20), 1)
        return frame

    def get_buffered_frames(self) -> list[np.ndarray]:
        return list(self.frame_buffer)

    def release(self) -> None:
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.connected = False
