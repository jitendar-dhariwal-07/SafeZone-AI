from dataclasses import dataclass
from typing import Any, Dict, List, Set, Tuple
from app.vision.types import TrackedWorker


def point_in_polygon(x: float, y: float, polygon: List[List[float]]) -> bool:
    """Ray-casting point-in-polygon test in normalized [0..1] coordinates."""
    n = len(polygon)
    if n < 3:
        return False
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi):
            inside = not inside
        j = i
    return inside


@dataclass
class ZoneTransition:
    camera_id: str
    zone_id: str
    zone_name: str
    track_id: int
    event: str  # "enter" | "exit"


class ZoneMonitor:
    """Monitors worker entry/exit across configured polygon zones."""

    def __init__(self) -> None:
        self._occupancy: Dict[Tuple[str, int], Set[str]] = {}

    def evaluate(
        self,
        camera_id: str,
        workers: List[TrackedWorker],
        zones: List[Dict[str, Any]],
        frame_width: int,
        frame_height: int,
    ) -> Tuple[List[ZoneTransition], Dict[int, List[Dict[str, Any]]]]:
        transitions: List[ZoneTransition] = []
        worker_zones: Dict[int, List[Dict[str, Any]]] = {}

        for worker in workers:
            fx, fy = worker.bbox.footpoint
            nx = fx / max(1, frame_width)
            ny = fy / max(1, frame_height)
            cx, cy = worker.bbox.center
            ncx = cx / max(1, frame_width)
            ncy = cy / max(1, frame_height)

            inside_zones: List[Dict[str, Any]] = []
            inside_ids: Set[str] = set()
            for zone in zones:
                poly = zone.get("polygon", [])
                if point_in_polygon(nx, ny, poly) or point_in_polygon(ncx, ncy, poly):
                    inside_zones.append(zone)
                    inside_ids.add(zone["id"])

            worker.zones_inside = [z["name"] for z in inside_zones]
            worker_zones[worker.track_id] = inside_zones

            key = (camera_id, worker.track_id)
            prev_ids = self._occupancy.get(key, set())

            for zid in inside_ids - prev_ids:
                z_obj = next((z for z in inside_zones if z["id"] == zid), None)
                transitions.append(
                    ZoneTransition(
                        camera_id=camera_id,
                        zone_id=zid,
                        zone_name=z_obj["name"] if z_obj else zid,
                        track_id=worker.track_id,
                        event="enter",
                    )
                )
            for zid in prev_ids - inside_ids:
                z_obj = next((z for z in zones if z["id"] == zid), None)
                transitions.append(
                    ZoneTransition(
                        camera_id=camera_id,
                        zone_id=zid,
                        zone_name=z_obj["name"] if z_obj else zid,
                        track_id=worker.track_id,
                        event="exit",
                    )
                )

            self._occupancy[key] = inside_ids

        return transitions, worker_zones
