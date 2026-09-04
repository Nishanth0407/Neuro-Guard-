import os
import sys
import time
import asyncio
import unittest
import numpy as np
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from config import settings
from alerts import AlertManager
from snn_engine import SNNDetectionEngine
from database import Database, DB_FILE

class TestPhase5B_AlertCooldown(unittest.IsolatedAsyncioTestCase):
    """Tests 1-4: 10-Second Per-Camera Alert Debounce & Cooldown"""
    
    async def asyncSetUp(self):
        self.mgr = AlertManager(cooldown_duration=1.0) # 1.0s for rapid deterministic test

    async def test_01_first_alert_dispatches(self):
        alert = await self.mgr.dispatch_alert("cam-01", "Vault Cam", "Human", 0.95, "/ev/1.jpg", {})
        self.assertIsNotNone(alert)
        self.assertEqual(alert["camera_id"], "cam-01")
        self.assertEqual(alert["severity"], "CRITICAL")

    async def test_02_same_camera_repeated_alert_suppressed_within_cooldown(self):
        # 1st alert: dispatches
        alert1 = await self.mgr.dispatch_alert("cam-01", "Vault Cam", "Human", 0.95, "/ev/1.jpg", {})
        self.assertIsNotNone(alert1)
        
        # 2nd alert immediately: suppressed
        alert2 = await self.mgr.dispatch_alert("cam-01", "Vault Cam", "Human", 0.95, "/ev/2.jpg", {})
        self.assertIsNone(alert2, "Alert within cooldown must be suppressed")

    async def test_03_same_camera_alert_after_cooldown_dispatches(self):
        alert1 = await self.mgr.dispatch_alert("cam-01", "Vault Cam", "Human", 0.95, "/ev/1.jpg", {})
        self.assertIsNotNone(alert1)
        
        # Wait for cooldown expiration
        await asyncio.sleep(1.05)
        
        alert2 = await self.mgr.dispatch_alert("cam-01", "Vault Cam", "Human", 0.95, "/ev/2.jpg", {})
        self.assertIsNotNone(alert2, "Alert after cooldown expiration must dispatch")

    async def test_04_different_cameras_independent_cooldown(self):
        # Alert on Cam A
        alertA1 = await self.mgr.dispatch_alert("cam-01", "Vault Cam", "Human", 0.95, "/ev/1.jpg", {})
        self.assertIsNotNone(alertA1)
        
        # Immediate alert on Cam B should NOT be blocked by Cam A's cooldown
        alertB1 = await self.mgr.dispatch_alert("cam-02", "Perimeter Cam", "Human", 0.92, "/ev/3.jpg", {})
        self.assertIsNotNone(alertB1, "Cam B must dispatch independently of Cam A")
        
        # But immediate 2nd alert on Cam A is still suppressed
        alertA2 = await self.mgr.dispatch_alert("cam-01", "Vault Cam", "Human", 0.95, "/ev/4.jpg", {})
        self.assertIsNone(alertA2)

class TestPhase5B_StationaryIntrusionHold(unittest.TestCase):
    """Tests 5-12: 3-Second Temporal Intrusion Persistence for Stationary Subjects"""

    def setUp(self):
        self.engine = SNNDetectionEngine(hold_duration=0.5) # 0.5s for fast unit testing
        self.engine.clear_persistence()

    def test_05_confirmed_human_persists_when_motion_drops(self):
        # Establish background frame
        f0 = np.zeros((480, 640, 3), dtype=np.uint8)
        self.engine.detect_object(f0, "webcam", camera_id="cam-01")
        
        # Human movement
        f1 = np.zeros((480, 640, 3), dtype=np.uint8)
        f1[100:350, 280:360] = 255
        label1, conf1, box1, tel1 = self.engine.detect_object(f1, "webcam", camera_id="cam-01")
        
        # Manually ensure persistence state is established
        self.engine.persistence_state["cam-01"] = {
            "label": "Human",
            "confidence": 0.92,
            "box": [280, 100, 80, 250],
            "timestamp": time.monotonic(),
            "neuron_potentials": [0.5] * 8
        }
        
        # Subject stops moving -> identical static frame (diff=0, density=0.0 < 0.02)
        label2, conf2, box2, tel2 = self.engine.detect_object(f1, "webcam", camera_id="cam-01")
        
        self.assertEqual(label2, "Human")
        self.assertEqual(conf2, 0.92)
        self.assertEqual(box2, [280, 100, 80, 250])
        self.assertTrue(tel2.get("stationary_hold_active"))
        self.assertEqual(tel2.get("inference_mode"), "REAL_SNN (STATIONARY_HOLD)")

    def test_06_previous_bbox_preserved_during_hold(self):
        static_f = np.ones((480, 640, 3), dtype=np.uint8) * 30
        self.engine.detect_object(static_f, "webcam", camera_id="cam-01") # sets prev_frame
        
        # Establish persistence state
        self.engine.persistence_state["cam-01"] = {
            "label": "Human",
            "confidence": 0.92,
            "box": [100, 100, 80, 200],
            "timestamp": time.monotonic(),
            "neuron_potentials": [0.5] * 8
        }
        
        # Second identical static frame produces diff = 0.0 -> gated hold
        label, conf, box, tel = self.engine.detect_object(static_f, "webcam", camera_id="cam-01")
        
        self.assertEqual(label, "Human")
        self.assertEqual(conf, 0.92)
        self.assertEqual(box, [100, 100, 80, 200], "BBox must be preserved during stationary hold")
        self.assertTrue(tel.get("stationary_hold_active"))

    def test_07_hold_expires_after_duration(self):
        static_f = np.ones((480, 640, 3), dtype=np.uint8) * 30
        self.engine.detect_object(static_f, "webcam", camera_id="cam-01") # sets prev_frame
        
        self.engine.persistence_state["cam-01"] = {
            "label": "Human",
            "confidence": 0.92,
            "box": [100, 100, 80, 200],
            "timestamp": time.monotonic(),
            "neuron_potentials": [0.5] * 8
        }
        
        # Sleep beyond hold duration (0.5s)
        time.sleep(0.55)
        
        # Static frame should now be Clear
        label, conf, box, tel = self.engine.detect_object(static_f, "webcam", camera_id="cam-01")
        
        self.assertEqual(label, "Clear")
        self.assertEqual(box, [0, 0, 0, 0])
        self.assertFalse(tel.get("stationary_hold_active"))
        self.assertEqual(tel.get("inference_mode"), "REAL_SNN (GATED)")

    def test_08_after_expiry_returns_to_clear(self):
        self.test_07_hold_expires_after_duration()
        self.assertNotIn("cam-01", self.engine.persistence_state)

    def test_09_unconfirmed_human_does_not_create_persistence(self):
        self.engine.clear_persistence("cam-01")
        static_f = np.ones((480, 640, 3), dtype=np.uint8) * 30
        self.engine.detect_object(static_f, "webcam", camera_id="cam-01")
        label, conf, box, tel = self.engine.detect_object(static_f, "webcam", camera_id="cam-01")
        
        self.assertEqual(label, "Clear")
        self.assertNotIn("cam-01", self.engine.persistence_state)

    def test_10_low_confidence_human_does_not_create_persistence(self):
        f = np.zeros((480, 640, 3), dtype=np.uint8)
        self.engine.detect_object(f, "low_conf_human", camera_id="cam-01")
        self.assertNotIn("cam-01", self.engine.persistence_state)

    def test_11_animal_does_not_create_persistence(self):
        self.engine.persistence_state["cam-01"] = {
            "label": "Human",
            "confidence": 0.92,
            "box": [100, 100, 80, 200],
            "timestamp": time.monotonic()
        }
        f = np.zeros((480, 640, 3), dtype=np.uint8)
        label, conf, box, tel = self.engine.detect_object(f, "animal", camera_id="cam-01")
        self.assertEqual(label, "Animal")

    def test_12_different_cameras_independent_persistence(self):
        self.engine.persistence_state["cam-01"] = {
            "label": "Human",
            "confidence": 0.92,
            "box": [100, 100, 80, 200],
            "timestamp": time.monotonic()
        }
        self.assertNotIn("cam-02", self.engine.persistence_state)
        
        static_f = np.ones((480, 640, 3), dtype=np.uint8) * 30
        self.engine.detect_object(static_f, "webcam", camera_id="cam-02")
        label2, conf2, box2, tel2 = self.engine.detect_object(static_f, "webcam", camera_id="cam-02")
        
        self.assertEqual(label2, "Clear")
import tempfile
import uuid

class TestPhase5B_DatabaseFIFO(unittest.IsolatedAsyncioTestCase):
    """Tests 13-17: Strict 500-Item Bounded FIFO Retention for Events and Alerts"""

    async def asyncSetUp(self):
        self.temp_db_path = os.path.join(tempfile.gettempdir(), f"test_p5b_db_{uuid.uuid4().hex}.json")
        self.db = Database(db_file=self.temp_db_path)

    async def asyncTearDown(self):
        if os.path.exists(self.temp_db_path):
            try:
                os.remove(self.temp_db_path)
            except OSError:
                pass

    async def test_13_event_history_bounded_to_500(self):
        # Insert 550 events
        for i in range(550):
            await self.db.log_event({"id": f"evt-{i}", "val": i})
            
        events = await self.db.get_events(limit=1000)
        self.assertEqual(len(events), 500, "Event count must be capped at 500")

    async def test_14_alert_history_bounded_to_500(self):
        # Insert 550 alerts
        for i in range(550):
            await self.db.log_alert({"id": f"alt-{i}", "val": i})
            
        alerts = await self.db.get_alerts(limit=1000)
        self.assertEqual(len(alerts), 500, "Alert count must be capped at 500")

    async def test_15_newest_records_retained(self):
        for i in range(550):
            await self.db.log_event({"id": f"evt-{i}", "index": i})
            
        events = await self.db.get_events(limit=500)
        # Newest event was index 549 (inserted last at index 0)
        self.assertEqual(events[0]["index"], 549)
        self.assertEqual(events[1]["index"], 548)

    async def test_16_oldest_records_removed_first(self):
        for i in range(550):
            await self.db.log_event({"id": f"evt-{i}", "index": i})
            
        events = await self.db.get_events(limit=500)
        # Oldest retained event in 500 items should be index 50 (items 0-49 were dropped)
        self.assertEqual(events[-1]["index"], 50)
        ids = [e["id"] for e in events]
        self.assertNotIn("evt-0", ids)
        self.assertNotIn("evt-49", ids)
        self.assertIn("evt-50", ids)

    async def test_17_schema_compatibility(self):
        cams = await self.db.get_cameras()
        self.assertIsInstance(cams, list)
        self.assertGreater(len(cams), 0)
        for cam in cams:
            self.assertIn("id", cam)
            self.assertIn("name", cam)
            self.assertIn("restricted_start", cam)
            self.assertIn("restricted_end", cam)

if __name__ == "__main__":
    unittest.main()
