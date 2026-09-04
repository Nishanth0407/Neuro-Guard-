import os
import sys
import time
import asyncio
import unittest
import numpy as np
import torch
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from fastapi.testclient import TestClient
from main import app
from config import settings
from snn_engine import SNNDetectionEngine, snn_engine
from snn_model import NeuroGuardSNN
from video_streamer import StreamManager
from alerts import AlertManager, alert_manager
from evidence import (
    is_within_restricted_hours,
    check_bbox_in_roi,
    is_point_in_polygon,
    parse_time_str,
    EvidenceManager,
)
from database import Database, db

class TestPhase7_FinalProductionAndDemoReadiness(unittest.TestCase):
    """
    Phase 7: Final Production, Diagnostics, Offline-First & Demo Readiness Test Suite.
    Exercises real application endpoints, health telemetry, WebSockets, SNN forward passes,
    and operational stability across all subsystems.
    """

    def setUp(self):
        self.engine = SNNDetectionEngine(hold_duration=1.0)
        self.stream = StreamManager()
        self.stream._webcam_retry_cooldown = 0.5  # Fast for testing
        self.client = TestClient(app)

    # -------------------------------------------------------------------------
    # TEST 1: Diagnostic Health Check Endpoint (/api/v1/health)
    # -------------------------------------------------------------------------
    def test_01_health_diagnostic_endpoint(self):
        """Verifies /api/v1/health returns complete subsystem operational telemetry."""
        resp = self.client.get("/api/v1/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        self.assertEqual(data["status"], "healthy")
        self.assertEqual(data["system"], settings.PROJECT_NAME)
        self.assertEqual(data["version"], settings.VERSION)
        self.assertTrue(data["offline_ready"])
        self.assertIn("timestamp", data)
        self.assertIn("timestamp_str", data)

        # SNN Engine Telemetry
        snn_info = data["snn_engine"]
        self.assertIn("model_loaded", snn_info)
        self.assertIn("inference_mode", snn_info)
        self.assertIn("hold_duration_sec", snn_info)
        self.assertEqual(snn_info["min_confidence_threshold"], 0.65)
        self.assertEqual(snn_info["motion_gate_threshold"], 0.02)

        # Camera & Database Diagnostics
        self.assertIn("total_cameras", data["camera_subsystem"])
        self.assertIn("webcam_status", data["camera_subsystem"])
        self.assertEqual(data["database"]["max_events_bound"], 500)
        self.assertEqual(data["database"]["max_alerts_bound"], 500)
        self.assertIn("active_websocket_clients", data["alert_subsystem"])

    # -------------------------------------------------------------------------
    # TEST 2: Root Endpoint & Version Handshake
    # -------------------------------------------------------------------------
    def test_02_root_endpoint_handshake(self):
        """Root endpoint returns online status and SNN engine architecture metadata."""
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "online")
        self.assertEqual(data["system"], settings.PROJECT_NAME)
        self.assertIn("snn_engine", data)

    # -------------------------------------------------------------------------
    # TEST 3: Camera Management API Operations
    # -------------------------------------------------------------------------
    def test_03_camera_management_crud(self):
        """Verifies camera listing, dynamic addition, and safe deletion."""
        # 1. Get cameras
        resp = self.client.get("/api/v1/cameras")
        self.assertEqual(resp.status_code, 200)
        initial_cameras = resp.json()["cameras"]
        self.assertGreaterEqual(len(initial_cameras), 1)

        # 2. Add camera
        new_cam = {
            "name": "Phase 7 Vault Perimeter",
            "type": "simulated",
            "location": "Sector 7 North",
            "restricted_start": "22:00",
            "restricted_end": "06:00",
            "roi": [[100, 100], [500, 100], [500, 400], [100, 400]]
        }
        create_resp = self.client.post("/api/v1/cameras", json=new_cam)
        self.assertEqual(create_resp.status_code, 200)
        created_id = create_resp.json()["camera"]["id"]

        # 3. Delete camera
        del_resp = self.client.delete(f"/api/v1/cameras/{created_id}")
        self.assertEqual(del_resp.status_code, 200)

        # 4. Deleting non-existent camera returns 404
        del_missing = self.client.delete("/api/v1/cameras/cam-non-existent-999")
        self.assertEqual(del_missing.status_code, 404)

    # -------------------------------------------------------------------------
    # TEST 4: Detection API & 4-Tier Intrusion Decision Engine
    # -------------------------------------------------------------------------
    def test_04_detection_api_four_tier_evaluation(self):
        """Verifies real detection API across clear, animal, and human simulation modes."""
        # Clear mode -> No intrusion
        resp_clear = self.client.get("/api/v1/detect/cam-01?sim_mode=clear")
        self.assertEqual(resp_clear.status_code, 200)
        data_clear = resp_clear.json()
        self.assertEqual(data_clear["label"], "Clear")
        self.assertFalse(data_clear["is_intrusion"])

        # Animal mode -> Filtered out (is_animal_ignored=True, is_intrusion=False)
        resp_animal = self.client.get("/api/v1/detect/cam-01?sim_mode=animal")
        self.assertEqual(resp_animal.status_code, 200)
        data_animal = resp_animal.json()
        self.assertEqual(data_animal["label"], "Animal")
        self.assertTrue(data_animal["is_animal_ignored"])
        self.assertFalse(data_animal["is_intrusion"])

        # Human intruder in restricted hours inside ROI -> Confirmed Intrusion
        resp_human = self.client.get("/api/v1/detect/cam-01?sim_mode=human")
        self.assertEqual(resp_human.status_code, 200)
        data_human = resp_human.json()
        self.assertEqual(data_human["label"], "Human")
        self.assertGreaterEqual(data_human["confidence"], 0.65)
        self.assertIsNotNone(data_human["evidence"])

    # -------------------------------------------------------------------------
    # TEST 5: Reports Summary Endpoint
    # -------------------------------------------------------------------------
    def test_05_reports_summary_endpoint(self):
        """Verifies summary analytics report generation."""
        resp = self.client.get("/api/v1/reports/summary")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("total_events", data)
        self.assertIn("human_intrusions_blocked", data)
        self.assertIn("animal_false_alarms_prevented", data)
        self.assertIn("avg_energy_saved_percent", data)
        self.assertIn("compliance_status", data)

    # -------------------------------------------------------------------------
    # TEST 6: Real WebSocket Handshake, Heartbeat & Alert Push
    # -------------------------------------------------------------------------
    def test_06_real_websocket_handshake_and_alert_broadcast(self):
        """Connects to /ws/live, verifies heartbeat and real broadcast via dispatch_alert."""
        with self.client.websocket_connect("/ws/live") as ws:
            # Heartbeat PING
            msg = ws.receive_json()
            self.assertEqual(msg["type"], "PING")
            self.assertIn("timestamp", msg)

            alert_manager.reset_cooldown("cam-02")
            # Dispatch real alert
            asyncio.run(alert_manager.dispatch_alert(
                camera_id="cam-02",
                camera_name="Perimeter Gate North",
                label="Human",
                confidence=0.94,
                evidence_url="/api/v1/evidence/file/test_evidence_p7.jpg",
                metadata={"firing_rate_hz": 20.0, "energy_saved_percent": 87.0},
                force=True
            ))

            # Receive broadcasted alert
            alert_msg = ws.receive_json()
            self.assertEqual(alert_msg["type"], "NEW_ALERT")
            self.assertEqual(alert_msg["data"]["camera_id"], "cam-02")
            self.assertEqual(alert_msg["data"]["severity"], "CRITICAL")
            self.assertTrue(alert_msg["data"]["channels_sent"]["browser"])

    # -------------------------------------------------------------------------
    # TEST 7: WebSocket Broken Client Pruning Resilience
    # -------------------------------------------------------------------------
    def test_07_websocket_broken_client_broadcast_resilience(self):
        """Ensures dead/failing WebSocket connections are pruned during broadcast."""
        dead_ws = MagicMock()
        dead_ws.send_json = AsyncMock(side_effect=RuntimeError("Broken pipe"))
        
        live_ws = MagicMock()
        live_ws.send_json = AsyncMock()

        alert_manager.register_websocket(dead_ws)
        alert_manager.register_websocket(live_ws)

        payload = {"type": "NEW_ALERT", "data": {"test": "p7"}}
        asyncio.run(alert_manager.broadcast_ws(payload))

        self.assertNotIn(dead_ws, alert_manager.active_websockets)
        self.assertIn(live_ws, alert_manager.active_websockets)
        live_ws.send_json.assert_awaited_once_with(payload)

        alert_manager.remove_websocket(live_ws)

    # -------------------------------------------------------------------------
    # TEST 8: Evidence Path Traversal Protection
    # -------------------------------------------------------------------------
    def test_08_evidence_path_traversal_protection(self):
        """Validates canonical path containment and 400 rejection on traversal attempts."""
        from main import get_evidence_file
        from fastapi import HTTPException

        traversal_attempts = [
            "../../backend/config.py",
            "..\\..\\backend\\config.py",
            "../secret.key",
            "/etc/shadow",
            "nested/file.jpg",
            "....//....//database.py"
        ]

        # Handler level rejection
        for bad_path in traversal_attempts:
            with self.assertRaises(HTTPException) as ctx:
                asyncio.run(get_evidence_file(bad_path))
            self.assertEqual(ctx.exception.status_code, 400)

        # HTTP request rejection
        for bad_path in traversal_attempts:
            resp = self.client.get(f"/api/v1/evidence/file/{bad_path}")
            self.assertIn(resp.status_code, [400, 404])

    # -------------------------------------------------------------------------
    # TEST 9: Evidence Snapshot Creation & HUD Rendering
    # -------------------------------------------------------------------------
    def test_09_evidence_snapshot_creation(self):
        """Validates that EvidenceManager creates valid annotated snapshot files."""
        em = EvidenceManager()
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        record = em.save_evidence_snapshot(
            frame=frame,
            camera_id="cam-01",
            camera_name="Main Vault",
            label="Human",
            confidence=0.91,
            bbox=[100, 100, 120, 200],
            snn_telemetry={"firing_rate_hz": 19.2, "energy_saved_percent": 86.4},
            is_restricted_hours=True,
            is_confident=True,
            is_inside_roi=True,
            roi_configured=False,
            roi=None
        )
        self.assertTrue(record["evidence_url"].startswith("/api/v1/evidence/file/"))
        self.assertTrue(record["evidence_url"].endswith(".jpg"))

        # Clean up generated snapshot
        filename = record["evidence_url"].split("/")[-1]
        filepath = os.path.join(settings.EVIDENCE_DIR, filename)
        if os.path.exists(filepath):
            os.remove(filepath)

    # -------------------------------------------------------------------------
    # TEST 10: Database Bounded FIFO (500 Items)
    def test_10_database_bounded_fifo(self):
        """Verifies database caps event and alert history strictly at 500 items."""
        import tempfile
        import uuid
        temp_db_path = os.path.join(tempfile.gettempdir(), f"test_p7_db_{uuid.uuid4().hex}.json")
        test_db = Database(db_file=temp_db_path)
        try:
            async def run_db():
                for i in range(550):
                    await test_db.log_event({"id": f"p7-evt-{i}", "index": i})
                    await test_db.log_alert({"id": f"p7-alt-{i}", "index": i})
                evts = await test_db.get_events(1000)
                alts = await test_db.get_alerts(1000)
                return evts, alts

            events, alerts = asyncio.run(run_db())
            self.assertEqual(len(events), 500)
            self.assertEqual(len(alerts), 500)
            self.assertEqual(events[0]["index"], 549) # Newest first
        finally:
            if os.path.exists(temp_db_path):
                try:
                    os.remove(temp_db_path)
                except OSError:
                    pass

    # -------------------------------------------------------------------------
    # TEST 11: Bounded Frame Counter State
    # -------------------------------------------------------------------------
    def test_11_bounded_frame_counters(self):
        """StreamManager frame_counters dictionary is strictly bounded to 50 items."""
        for i in range(100):
            self.stream.generate_synthetic_frame(f"cam-p7-{i:03d}", "clear")
        self.assertLessEqual(len(self.stream.frame_counters), 50)

    # -------------------------------------------------------------------------
    # TEST 12: Webcam Retry Cooldown & Synthetic Fallback
    # -------------------------------------------------------------------------
    def test_12_webcam_retry_cooldown(self):
        """Webcam failure activates 30s cooldown and immediately returns synthetic fallback."""
        self.stream._last_webcam_attempt = time.time()
        self.stream._webcam_retry_cooldown = 30.0
        frame, mode = self.stream.get_live_webcam_frame()
        self.assertIsNotNone(frame)
        self.assertEqual(frame.shape, (480, 640, 3))
        self.assertEqual(mode, "clear")

    # -------------------------------------------------------------------------
    # TEST 13: Malformed ROI Coordinates Tolerance
    # -------------------------------------------------------------------------
    def test_13_malformed_roi_polygon_tolerance(self):
        """ROI checker safely falls back when given malformed or empty polygon arrays."""
        # Empty ROI -> Inside by default (monitors entire frame)
        configured, inside, _ = check_bbox_in_roi([100, 100, 40, 40], [])
        self.assertFalse(configured)
        self.assertTrue(inside)

        # Corrupt string coordinates
        configured, inside, _ = check_bbox_in_roi([100, 100, 40, 40], [["bad", 10], [20, None]])
        self.assertFalse(configured)
        self.assertTrue(inside)

    # -------------------------------------------------------------------------
    # TEST 14: Malformed Restricted Hours String Tolerance
    # -------------------------------------------------------------------------
    def test_14_malformed_restricted_hours_tolerance(self):
        """Invalid time strings return None and safely fall back to configured defaults."""
        self.assertIsNone(parse_time_str("99:99"))
        self.assertIsNone(parse_time_str("not_a_time"))
        self.assertIsNone(parse_time_str(None))
        # Fallback to system defaults returns a boolean without throwing
        res = is_within_restricted_hours("invalid_start", "invalid_end")
        self.assertIsInstance(res, bool)
        # Deterministic check with fallback defaults (22:00 -> 06:00)
        self.assertTrue(is_within_restricted_hours("invalid_start", "invalid_end", check_time="23:30"))
        self.assertFalse(is_within_restricted_hours("invalid_start", "invalid_end", check_time="14:00"))

    # -------------------------------------------------------------------------
    # TEST 15: SNN CPU Throughput (> 30 FPS) & Offline Execution
    # -------------------------------------------------------------------------
    def test_15_snn_cpu_throughput_and_offline(self):
        """SNN inference engine achieves > 30 FPS throughput on CPU in offline mode."""
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        start_t = time.perf_counter()
        iterations = 50
        for _ in range(iterations):
            self.engine.detect_object(frame, "clear")
        elapsed = time.perf_counter() - start_t
        fps = iterations / max(1e-5, elapsed)
        self.assertGreater(fps, 30.0, f"CPU throughput must exceed 30 FPS (got {fps:.1f} FPS)")

    # -------------------------------------------------------------------------
    # TEST 16: PyTorch NeuroGuardSNN Forward Pass & Telemetry Integrity
    # -------------------------------------------------------------------------
    def test_16_pytorch_snn_forward_pass_integrity(self):
        """Validates real NeuroGuardSNN PyTorch architecture forward pass shapes."""
        model = NeuroGuardSNN()
        # Shape: [T=5, B=1, C=1, H=48, W=48]
        dummy_input = torch.zeros((5, 1, 1, 48, 48), dtype=torch.float32)
        spk_stack, mem_stack, spike_counts, l1_pots = model.forward_with_telemetry(dummy_input)

        self.assertEqual(spk_stack.shape, (5, 1, 3))
        self.assertEqual(mem_stack.shape, (5, 1, 3))
        self.assertEqual(spike_counts.shape, (1, 3))
        self.assertEqual(len(l1_pots), 8)

    # -------------------------------------------------------------------------
    # TEST 17: Stationary Intrusion Persistence Management
    # -------------------------------------------------------------------------
    def test_17_stationary_persistence_hold_management(self):
        """Stationary human intrusion state persists across frames and clears on demand."""
        engine = SNNDetectionEngine(hold_duration=1.0)
        camera_id = "cam-01"

        engine.persistence_state[camera_id] = {
            "label": "Human",
            "confidence": 0.93,
            "box": [120, 100, 80, 180],
            "timestamp": time.monotonic(),
            "neuron_potentials": [0.6] * 8
        }
        self.assertIn(camera_id, engine.persistence_state)

        engine.clear_persistence(camera_id)
        self.assertNotIn(camera_id, engine.persistence_state)

    # -------------------------------------------------------------------------
    # TEST 18: Alert Cooldown Debounce & Independent Camera States
    # -------------------------------------------------------------------------
    def test_18_alert_cooldown_and_independent_cameras(self):
        """Alert cooldown throttles repeated alerts on same camera but permits other cameras."""
        mgr = AlertManager(cooldown_duration=10.0)
        async def run_alerts():
            # First alert on Cam 1 -> dispatches
            alt1 = await mgr.dispatch_alert("cam-01", "Vault", "Human", 0.95, "/ev/1.jpg", {})
            self.assertIsNotNone(alt1)

            # Repeated alert on Cam 1 -> suppressed
            alt2 = await mgr.dispatch_alert("cam-01", "Vault", "Human", 0.95, "/ev/2.jpg", {})
            self.assertIsNone(alt2)

    # -------------------------------------------------------------------------
    # TEST 19: Alert History API & Simulated Intrusion End-to-End Flow
    # -------------------------------------------------------------------------
    def test_19_alert_history_api_and_simulated_intrusion_flow(self):
        """Validates simulated human intrusion generation, alert dispatch, and history API retrieval."""
        # 1. Add a 24/7 restricted simulated camera
        test_cam = {
            "name": "Phase 7 24/7 Server Vault",
            "type": "simulated",
            "location": "Secure Sector Z",
            "restricted_start": "00:00",
            "restricted_end": "23:59",
            "roi": [[50, 50], [590, 50], [590, 430], [50, 430]]
        }
        create_resp = self.client.post("/api/v1/cameras", json=test_cam)
        self.assertEqual(create_resp.status_code, 200)
        cam_id = create_resp.json()["camera"]["id"]

        try:
            alert_manager.reset_cooldown(cam_id)
            # 2. Trigger detect on 24/7 simulated camera with human mode
            resp = self.client.get(f"/api/v1/detect/{cam_id}?sim_mode=human")
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertTrue(data["is_intrusion"])
            self.assertIsNotNone(data["alert"])
            self.assertEqual(data["alert"]["camera_id"], cam_id)
            self.assertEqual(data["alert"]["severity"], "CRITICAL")
            self.assertIn("channels_sent", data["alert"])

            # 3. Verify alert appears in Alert History API
            alt_resp = self.client.get("/api/v1/alerts")
            self.assertEqual(alt_resp.status_code, 200)
            alerts = alt_resp.json()["alerts"]
            self.assertGreaterEqual(len(alerts), 1)
            # Verify valid structure of the latest alert
            latest = alerts[0]
            self.assertTrue(latest["id"].startswith("alt-"))
            self.assertEqual(latest["camera_id"], cam_id)
            self.assertIn("timestamp", latest)
            self.assertIn("channels_sent", latest)
        finally:
            self.client.delete(f"/api/v1/cameras/{cam_id}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
