import json
import os
import asyncio
import time
from typing import List, Dict, Any, Optional
from config import settings

DB_FILE = os.path.join(settings.DATA_DIR, "neuroguard_db.json")

class Database:
    """
    Thread-safe / Async-safe Local JSON Database with Strict Bounded FIFO Storage:
    - Maximum 500 event records (newest retained, oldest dropped)
    - Maximum 500 alert records (newest retained, oldest dropped)
    - Safe read/write operations with async locking
    """
    MAX_EVENTS: int = 500
    MAX_ALERTS: int = 500

    def __init__(self):
        self.lock = asyncio.Lock()
        self._ensure_db()

    def _ensure_db(self):
        if not os.path.exists(DB_FILE):
            initial_data = {
                "cameras": [
                    {
                        "id": "cam-01",
                        "name": "Main Entrance Vault",
                        "type": "simulated",
                        "location": "Building A - Ground Floor",
                        "status": "Active",
                        "restricted_start": "22:00",
                        "restricted_end": "06:00",
                        "roi": [[100, 100], [540, 100], [540, 420], [100, 420]],
                        "fps": 30,
                        "created_at": time.time()
                    },
                    {
                        "id": "cam-02",
                        "name": "Perimeter Gate North",
                        "type": "simulated",
                        "location": "Outdoor Perimeter",
                        "status": "Active",
                        "restricted_start": "20:00",
                        "restricted_end": "07:00",
                        "roi": [[50, 50], [590, 50], [590, 430], [50, 430]],
                        "fps": 30,
                        "created_at": time.time()
                    },
                    {
                        "id": "cam-03",
                        "name": "Server Room Corridor",
                        "type": "webcam",
                        "location": "Building B - Floor 2",
                        "status": "Active",
                        "restricted_start": "00:00",
                        "restricted_end": "23:59",
                        "roi": [[80, 80], [560, 80], [560, 400], [80, 400]],
                        "fps": 30,
                        "created_at": time.time()
                    }
                ],
                "events": [],
                "alerts": [],
                "settings": {
                    "energy_mode": "Ultra-Low Power SNN",
                    "animal_filter": True,
                    "restricted_hours_active": True,
                    "sound_alarm": True
                }
            }
            with open(DB_FILE, "w") as f:
                json.dump(initial_data, f, indent=2)

    def _read(self) -> Dict[str, Any]:
        try:
            with open(DB_FILE, "r") as f:
                data = json.load(f)
                data.setdefault("cameras", [])
                data.setdefault("events", [])
                data.setdefault("alerts", [])
                data.setdefault("settings", {})
                # Enforce FIFO limits on load
                data["events"] = data["events"][:self.MAX_EVENTS]
                data["alerts"] = data["alerts"][:self.MAX_ALERTS]
                return data
        except Exception:
            return {"cameras": [], "events": [], "alerts": [], "settings": {}}

    def _write(self, data: Dict[str, Any]):
        data["events"] = data.get("events", [])[:self.MAX_EVENTS]
        data["alerts"] = data.get("alerts", [])[:self.MAX_ALERTS]
        with open(DB_FILE, "w") as f:
            json.dump(data, f, indent=2)

    async def get_cameras(self) -> List[Dict[str, Any]]:
        async with self.lock:
            data = self._read()
            return data.get("cameras", [])

    async def add_camera(self, camera: Dict[str, Any]) -> Dict[str, Any]:
        async with self.lock:
            data = self._read()
            data["cameras"].append(camera)
            self._write(data)
            return camera

    async def update_camera(self, cam_id: str, update_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        async with self.lock:
            data = self._read()
            for cam in data["cameras"]:
                if cam["id"] == cam_id:
                    cam.update(update_data)
                    self._write(data)
                    return cam
            return None

    async def delete_camera(self, cam_id: str) -> bool:
        async with self.lock:
            data = self._read()
            initial_count = len(data["cameras"])
            data["cameras"] = [c for c in data["cameras"] if c["id"] != cam_id]
            if len(data["cameras"]) < initial_count:
                self._write(data)
                return True
            return False

    async def log_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        async with self.lock:
            data = self._read()
            data["events"].insert(0, event)
            # Strict bounded FIFO retention: Keep newest MAX_EVENTS (500)
            data["events"] = data["events"][:self.MAX_EVENTS]
            self._write(data)
            return event

    async def get_events(self, limit: int = 50) -> List[Dict[str, Any]]:
        async with self.lock:
            data = self._read()
            return data.get("events", [])[:limit]

    async def clear_events(self):
        async with self.lock:
            data = self._read()
            data["events"] = []
            self._write(data)

    async def log_alert(self, alert: Dict[str, Any]) -> Dict[str, Any]:
        async with self.lock:
            data = self._read()
            data["alerts"].insert(0, alert)
            # Strict bounded FIFO retention: Keep newest MAX_ALERTS (500)
            data["alerts"] = data["alerts"][:self.MAX_ALERTS]
            self._write(data)
            return alert

    async def get_alerts(self, limit: int = 50) -> List[Dict[str, Any]]:
        async with self.lock:
            data = self._read()
            return data.get("alerts", [])[:limit]

    async def clear_alerts(self):
        async with self.lock:
            data = self._read()
            data["alerts"] = []
            self._write(data)

db = Database()
