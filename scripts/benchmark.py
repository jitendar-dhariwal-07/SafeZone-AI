"""Local CPU pipeline benchmark for SafeZone AI."""
import sys
import time
from pathlib import Path
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.vision.capture import VideoCaptureManager
from app.vision.detector import DemoDetectionAdapter
from app.vision.near_miss_radar import NearMissRadar
from app.vision.tracker import WorkerTracker
from app.vision.zones import ZoneMonitor


def run_benchmark(num_frames: int = 100) -> None:
    cap = VideoCaptureManager("demo", "demo://bench", width=640, height=360)
    cap.open()
    detector = DemoDetectionAdapter()
    tracker = WorkerTracker()
    zone_monitor = ZoneMonitor()
    radar = NearMissRadar()
    zones = [
        {
            "id": "z-bench",
            "name": "Machinery Zone",
            "severity": "HIGH",
            "is_restricted": True,
            "is_hazardous": True,
            "required_ppe": ["helmet", "vest"],
            "polygon": [[0.55, 0.35], [0.95, 0.35], [0.95, 0.92], [0.55, 0.92]],
        }
    ]

    latencies = []
    t_start = time.perf_counter()
    for _ in range(num_frames):
        ok, frame = cap.read_frame()
        if not ok or frame is None:
            continue
        dets, det_ms = detector.detect(frame)
        workers, vehicles = tracker.update(dets)
        _, wz = zone_monitor.evaluate("bench", workers, zones, 640, 360)
        for w in workers:
            radar.assess_worker(w, vehicles, wz.get(w.track_id, []))
        latencies.append(det_ms)

    total_s = time.perf_counter() - t_start
    cap.release()
    mem_mb = psutil.Process().memory_info().rss / (1024 * 1024)
    print(f"Frames processed: {num_frames}")
    print(f"Total time: {total_s:.2f}s")
    print(f"Throughput (Demo Pipeline): {num_frames / total_s:.1f} FPS")
    print(f"Mean detection latency: {sum(latencies) / len(latencies):.2f} ms")
    print(f"Process RSS Memory: {mem_mb:.1f} MB")


if __name__ == "__main__":
    run_benchmark()
