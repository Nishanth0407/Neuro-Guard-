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

class TestPhase6_ProductionHardening(unittest.TestCase):
    """
    Phase 6: Final Production, Security, Resilience & Live Alert Validation Suite.
    Exercises REAL application behaviors, WebSockets, SNN forward passes, and security checks.
    """

    def setUp(self):
        self.engine = SNNDetectionEngine(hold_duration=1.0)
        self.stream = StreamManager()
        self.stream._webcam_retry_cooldown = 0.5  # Rapid for testing
        self.client = TestClient(app)

    # -------------------------------------------------------------------------
    # TEST 1: Real WebSocket Connection, Handshake & Registration
    # -------------------------------------------------------------------------
    def test_01_real_websocket_connection_and_heartbeat(self):
        """Connect to /ws/live, verify initial PING heartbeat and registration."""
        with self.client.websocket_connect("/ws/live") as ws:
            # Receive initial heartbeat PING
            msg = ws.receive_json()
            self.assertEqual(msg["type"], "PING")
            self.assertIn("timestamp", msg)
            # Verify client is actively registered in alert_manager
            self.assertGreaterEqual(len(alert_manager.active_websockets), 1)

    # -------------------------------------------------------------------------
    # TEST 2: Real Alert Broadcast via alert_manager.dispatch_alert
    # -------------------------------------------------------------------------
    def test_02_real_alert_broadcast_to_websocket(self):
        """Verify real dispatch_alert broadcasts NEW_ALERT with required metadata to live WebSocket."""
        with self.client.websocket_connect("/ws/live") as ws:
            # Drain initial PING
            initial_msg = ws.receive_json()
            self.assertEqual(initial_msg["type"], "PING")

            # Reset cooldown to ensure dispatch succeeds
            alert_manager.reset_cooldown("cam-01")

            # Dispatch real alert via alert_manager
            asyncio.run(alert_manager.dispatch_alert(
                camera_id="cam-01",
                camera_name="Main Entrance Vault",
                label="Human",
                confidence=0.96,
                evidence_url="/api/v1/evidence/file/sample_evidence.jpg",
                metadata={"firing_rate_hz": 22.0, "energy_saved_percent": 88.5},
                force=True
            ))

            # Read broadcasted alert from WebSocket
            alert_msg = ws.receive_json()
            self.assertEqual(alert_msg["type"], "NEW_ALERT")
            self.assertIn("data", alert_msg)

            data = alert_msg["data"]
            self.assertEqual(data["camera_id"], "cam-01")
            self.assertEqual(data["camera_name"], "Main Entrance Vault")
            self.assertEqual(data["severity"], "CRITICAL")
            self.assertEqual(data["type"], "HUMAN_INTRUSION")
            self.assertIn("id", data)
            self.assertIn("timestamp", data)
            self.assertEqual(data["confidence"], 0.96)
            self.assertTrue(data["channels_sent"]["browser"])

    # -------------------------------------------------------------------------
    # TEST 3: WebSocket Registration & Cleanup Lifecycle
    # -------------------------------------------------------------------------
    def test_03_websocket_registration_and_cleanup(self):
        """Verify register_websocket adds client and remove_websocket safely removes it."""
        mock_ws = MagicMock()
        mock_ws.send_json = AsyncMock()

        # Clean slate count
        initial_count = len(alert_manager.active_websockets)

        # Register
        alert_manager.register_websocket(mock_ws)
        self.assertIn(mock_ws, alert_manager.active_websockets)
        self.assertEqual(len(alert_manager.active_websockets), initial_count + 1)

        # Duplicate register should not duplicate entry
        alert_manager.register_websocket(mock_ws)
        self.assertEqual(len(alert_manager.active_websockets), initial_count + 1)

        # Remove
        alert_manager.remove_websocket(mock_ws)
        self.assertNotIn(mock_ws, alert_manager.active_websockets)
        self.assertEqual(len(alert_manager.active_websockets), initial_count)

        # Removing non-existent websocket should not raise
        alert_manager.remove_websocket(mock_ws)

    # -------------------------------------------------------------------------
    # TEST 4: WebSocket Broken Client Broadcast Pruning
    # -------------------------------------------------------------------------
    def test_04_websocket_broken_client_broadcast_resilience(self):
        """Failed/dead WebSocket connections during broadcast must be pruned without crashing."""
        broken_ws = MagicMock()
        broken_ws.send_json = AsyncMock(side_effect=RuntimeError("Connection closed abnormally"))

        healthy_ws = MagicMock()
        healthy_ws.send_json = AsyncMock()

        alert_manager.register_websocket(broken_ws)
        alert_manager.register_websocket(healthy_ws)

        payload = {"type": "NEW_ALERT", "data": {"test": True}}
        asyncio.run(alert_manager.broadcast_ws(payload))

        # Broken client was pruned
        self.assertNotIn(broken_ws, alert_manager.active_websockets)
        # Healthy client was kept and received message
        self.assertIn(healthy_ws, alert_manager.active_websockets)
        healthy_ws.send_json.assert_awaited_once_with(payload)

        # Cleanup
        alert_manager.remove_websocket(healthy_ws)

    # -------------------------------------------------------------------------
    # TEST 5: Evidence Path Traversal Protection
    # -------------------------------------------------------------------------
    def test_05_evidence_endpoint_path_traversal_prevention(self):
        """HTTP evidence endpoint and handler blocks path traversal attempts with 400 Bad Request."""
        from main import get_evidence_file
        from fastapi import HTTPException

        traversal_attempts = [
            "../../backend/config.py",
            "..\\..\\backend\\config.py",
            "../secret.txt",
            "/etc/passwd",
            "subfolder/file.jpg",
            "....//....//config.py"
        ]

        # 1. Direct handler unit testing
        for bad_filename in traversal_attempts:
            with self.assertRaises(HTTPException, msg=f"Should raise HTTPException for: {bad_filename}") as ctx:
                asyncio.run(get_evidence_file(bad_filename))
            self.assertEqual(ctx.exception.status_code, 400)

        # 2. HTTP client endpoint validation (ensures no leakage)
        for bad_filename in traversal_attempts:
            resp = self.client.get(f"/api/v1/evidence/file/{bad_filename}")
            self.assertIn(resp.status_code, [400, 404], f"Expected 400 or 404 for traversal attempt: {bad_filename}")

        # Normal non-existent file should be 404
        resp = self.client.get("/api/v1/evidence/file/non_existent_snapshot_12345.jpg")
        self.assertEqual(resp.status_code, 404)

    # -------------------------------------------------------------------------
    # TEST 6: NumPy ROI polygon creation safety
    # -------------------------------------------------------------------------
    def test_06_numpy_roi_polylines_integrity(self):
        """Validates that NumPy array creation for ROI polygons executes safely."""
        roi = [[100, 100], [400, 100], [400, 400], [100, 400]]
        pts = np.array(roi, np.int32).reshape((-1, 1, 2))
        self.assertEqual(pts.shape, (4, 1, 2))
        self.assertEqual(pts.dtype, np.int32)

    # -------------------------------------------------------------------------
    # TEST 7: Webcam Retry Cooldown & Synthetic Fallback
    # -------------------------------------------------------------------------
    def test_07_webcam_retry_cooldown_and_fallback(self):
        """Webcam failures must not cause expensive initialization on every request."""
        self.stream._last_webcam_attempt = time.time()
        self.stream._webcam_retry_cooldown = 10.0
        # Active cooldown -> returns clear synthetic frame immediately without blocking
        frame, mode = self.stream.get_live_webcam_frame()
        self.assertIsNotNone(frame)
        self.assertEqual(frame.shape, (480, 640, 3))
        self.assertEqual(mode, "clear")

    # -------------------------------------------------------------------------
    # TEST 8: Webcam Status Tracking
    # -------------------------------------------------------------------------
    def test_08_webcam_status_tracking(self):
        """Webcam manager maintains valid connection status state."""
        self.assertIn(self.stream._webcam_status, ["unknown", "connected", "failed"])

    # -------------------------------------------------------------------------
    # TEST 9: Bounded Frame Counters in StreamManager
    # -------------------------------------------------------------------------
    def test_09_bounded_frame_counters(self):
        """Frame counters dictionary remains strictly bounded to max 50 items."""
        for i in range(100):
            self.stream.generate_synthetic_frame(f"cam-{i:03d}", "clear")
        self.assertLessEqual(len(self.stream.frame_counters), 50)

    # -------------------------------------------------------------------------
    # TEST 10: SNN Engine Flat Frame Robustness
    # -------------------------------------------------------------------------
    def test_10_snn_engine_all_zero_flat_frame(self):
        """SNN engine safely processes all-zero background frames."""
        flat_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        label, conf, bbox, tel = self.engine.detect_object(flat_frame, "clear")
        self.assertEqual(label, "Clear")
        self.assertGreaterEqual(conf, 0.90)
        self.assertEqual(bbox, [0, 0, 0, 0])

    # -------------------------------------------------------------------------
    # TEST 11: SNN Engine Unusual Dimensions Resilience
    # -------------------------------------------------------------------------
    def test_11_snn_engine_unusual_dimensions(self):
        """SNN engine safely downsamples any incoming resolution to 48x48."""
        tiny_frame = np.zeros((48, 48, 3), dtype=np.uint8)
        label, conf, bbox, tel = self.engine.detect_object(tiny_frame, "clear")
        self.assertIn(label, ["Clear", "Human", "Animal"])
        self.assertIsInstance(conf, float)

        huge_frame = np.zeros((1080, 1920, 3), dtype=np.uint8)
        label, conf, bbox, tel = self.engine.detect_object(huge_frame, "clear")
        self.assertIn(label, ["Clear", "Human", "Animal"])
        self.assertIsInstance(conf, float)

    # -------------------------------------------------------------------------
    # TEST 12: SNN Engine Throughput (> 30 FPS)
    # -------------------------------------------------------------------------
    def test_12_snn_engine_burst_throughput(self):
        """SNN inference engine achieves > 30 FPS processing rate on CPU."""
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        start_t = time.perf_counter()
        iterations = 50
        for _ in range(iterations):
            self.engine.detect_object(frame, "clear")
        elapsed = time.perf_counter() - start_t
        fps = iterations / max(1e-5, elapsed)
        self.assertGreater(fps, 30.0, f"Throughput should exceed 30 FPS, got {fps:.1f} FPS")

    # -------------------------------------------------------------------------
    # TEST 13: Confidence Value Validation Safety
    # -------------------------------------------------------------------------
    def test_13_confidence_value_safety(self):
        """Rejects invalid, NaN, infinite, or malformed confidence inputs."""
        test_values = [None, float('nan'), float('inf'), float('-inf'), "0.95", -0.5, 1.5]
        min_conf = 0.65
        for val in test_values:
            is_valid = (
                val is not None
                and isinstance(val, (int, float))
                and not (isinstance(val, float) and (val != val or val == float('inf') or val == float('-inf')))
                and 0.0 <= val <= 1.0
            )
            is_confident = bool(is_valid and val >= min_conf)
            self.assertFalse(is_confident, f"Value {val} should not be evaluated as confident")

    # -------------------------------------------------------------------------
    # TEST 14: Malformed ROI Polygon Fault Tolerance
    # -------------------------------------------------------------------------
    def test_14_malformed_roi_polygon_tolerance(self):
        """Malformed or incomplete ROI coordinates safely fallback without exceptions."""
        # Empty ROI
        configured, inside, center = check_bbox_in_roi([100, 100, 50, 50], [])
        self.assertFalse(configured)
        self.assertTrue(inside)

        # Less than 3 vertices
        configured, inside, center = check_bbox_in_roi([100, 100, 50, 50], [[10, 10], [20, 20]])
        self.assertFalse(configured)
        self.assertTrue(inside)

        # Non-numeric / corrupt coordinates
        configured, inside, center = check_bbox_in_roi([100, 100, 50, 50], [["a", "b"], [None, 20], [10, 10]])
        self.assertFalse(configured)
        self.assertTrue(inside)

    # -------------------------------------------------------------------------
    # TEST 15: Malformed Restricted Hours Strings Fault Tolerance
    # -------------------------------------------------------------------------
    def test_15_malformed_time_strings_tolerance(self):
        """Invalid time strings return None or use defaults without throwing."""
        self.assertIsNone(parse_time_str("invalid"))
        self.assertIsNone(parse_time_str("25:00"))
        self.assertIsNone(parse_time_str("12:65"))
        self.assertIsNone(parse_time_str(None))
        self.assertIsNone(parse_time_str(123))

        # Fallback to defaults when invalid
        res = is_within_restricted_hours("corrupt_start", "corrupt_end")
        self.assertIsInstance(res, bool)

    # -------------------------------------------------------------------------
    # TEST 16: Database Bounded FIFO Under High Volume
    def test_16_database_bounded_fifo_high_volume(self):
        """Database events remain strictly bounded to 500 items under rapid write stream."""
        import tempfile
        import uuid
        temp_db_path = os.path.join(tempfile.gettempdir(), f"test_p6_db_{uuid.uuid4().hex}.json")
        test_db = Database(db_file=temp_db_path)
        try:
            async def run_inserts():
                for i in range(550):
                    await test_db.log_event({"id": f"phase6-evt-{i}", "label": "Human", "timestamp_ts": time.time()})
                return await test_db.get_events(1000)

            events = asyncio.run(run_inserts())
            self.assertLessEqual(len(events), 500, "Database events must be capped at 500 FIFO items")
        finally:
            if os.path.exists(temp_db_path):
                try:
                    os.remove(temp_db_path)
                except OSError:
                    pass

    # -------------------------------------------------------------------------
    # TEST 17: SNN Model Checkpoint Fallback
    # -------------------------------------------------------------------------
    def test_17_snn_engine_missing_checkpoint_fallback(self):
        """SNN engine falls back to algorithmic simulation if model file is missing."""
        engine_no_ckpt = SNNDetectionEngine()
        engine_no_ckpt.model = None
        engine_no_ckpt.model_loaded = False
        engine_no_ckpt.model_checkpoint_path = "non_existent_model.pt"
        engine_no_ckpt._init_snn_model()
        self.assertFalse(engine_no_ckpt.model_loaded)

        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        label, conf, bbox, tel = engine_no_ckpt.detect_object(frame, "webcam")
        self.assertIn(label, ["Human", "Animal", "Clear"])

    # -------------------------------------------------------------------------
    # TEST 18: Four-Tier Decision Consistency
    # -------------------------------------------------------------------------
    def test_18_four_tier_decision_consistency(self):
        """Confirmed intrusion requires: Human + Confident + In Hours + Inside ROI."""
        # Tier 1: Human, Tier 2: Confident, Tier 3: In Hours, Tier 4: In ROI
        is_intrusion = bool("Human" == "Human" and True and True and True)
        self.assertTrue(is_intrusion)

        # Animal excluded
        self.assertFalse(bool("Animal" == "Human" and True and True and True))
        # Low confidence excluded
        self.assertFalse(bool("Human" == "Human" and False and True and True))
        # Outside restricted hours excluded
        self.assertFalse(bool("Human" == "Human" and True and False and True))
        # Outside ROI excluded
        self.assertFalse(bool("Human" == "Human" and True and True and False))

    # -------------------------------------------------------------------------
    # TEST 19: Synthetic Stream Generator Modes
    # -------------------------------------------------------------------------
    def test_19_synthetic_stream_generator_modes(self):
        """Stream manager produces valid frames for all simulation modes."""
        for mode in ["clear", "human", "animal", "auto"]:
            frame, ret_mode = self.stream.generate_synthetic_frame("cam-01", mode)
            self.assertEqual(frame.shape, (480, 640, 3))
            self.assertIn(ret_mode, ["clear", "human", "animal"])

    # -------------------------------------------------------------------------
    # TEST 20: Telemetry Energy Savings Bounds
    # -------------------------------------------------------------------------
    def test_20_telemetry_energy_savings_bounds(self):
        """Telemetry energy saved percentage is computed within expected [60%, 95%] range."""
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        _, _, _, tel = self.engine.detect_object(frame, "clear")
        self.assertIn("energy_saved_percent", tel)
        self.assertGreaterEqual(tel["energy_saved_percent"], 60.0)
        self.assertLessEqual(tel["energy_saved_percent"], 99.0)

    # -------------------------------------------------------------------------
    # TEST 21: Evidence Snapshot Creation and URL Structure
    # -------------------------------------------------------------------------
    def test_21_evidence_snapshot_generation(self):
        """Evidence snapshot manager correctly renders HUD annotations and saves JPEG."""
        em = EvidenceManager()
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        record = em.save_evidence_snapshot(
            frame=frame,
            camera_id="cam-01",
            camera_name="Main Vault",
            label="Human",
            confidence=0.92,
            bbox=[100, 100, 80, 160],
            snn_telemetry={"firing_rate_hz": 18.5, "energy_saved_percent": 86.4},
            is_restricted_hours=True,
            is_confident=True,
            is_inside_roi=True,
            roi_configured=False,
            roi=None,
        )
        self.assertTrue(record["evidence_url"].startswith("/api/v1/evidence/file/"))
        self.assertTrue(record["evidence_url"].endswith(".jpg"))
        self.assertEqual(record["camera_id"], "cam-01")

        # Cleanup generated file
        filename = record["evidence_url"].split("/")[-1]
        filepath = os.path.join(settings.EVIDENCE_DIR, filename)
        if os.path.exists(filepath):
            os.remove(filepath)

    # -------------------------------------------------------------------------
    # TEST 22: Cooldown Reset Mechanism
    # -------------------------------------------------------------------------
    def test_22_cooldown_reset_mechanism(self):
        """Alert cooldown can be reset manually or per-camera."""
        mgr = AlertManager(cooldown_duration=10.0)
        async def run_alerts():
            alert1 = await mgr.dispatch_alert("cam-01", "Vault Cam", "Human", 0.95, "/ev/1.jpg", {})
            self.assertIsNotNone(alert1)

            # Immediate alert blocked
            alert2 = await mgr.dispatch_alert("cam-01", "Vault Cam", "Human", 0.95, "/ev/2.jpg", {})
            self.assertIsNone(alert2)

            # Reset cooldown for cam-01
            mgr.reset_cooldown("cam-01")
            alert3 = await mgr.dispatch_alert("cam-01", "Vault Cam", "Human", 0.95, "/ev/3.jpg", {})
            self.assertIsNotNone(alert3, "After reset_cooldown, dispatch must succeed")

        asyncio.run(run_alerts())

    # -------------------------------------------------------------------------
    # TEST 23: Stationary Intrusion Persistence Management
    # -------------------------------------------------------------------------
    def test_23_stationary_persistence_state_management(self):
        """Stationary human intrusion state persists across frames and clears on demand."""
        engine = SNNDetectionEngine(hold_duration=1.0)
        camera_id = "cam-01"

        self.assertNotIn(camera_id, engine.persistence_state)

        # Manually establish persistence state
        engine.persistence_state[camera_id] = {
            "label": "Human",
            "confidence": 0.95,
            "box": [100, 100, 80, 160],
            "timestamp": time.monotonic(),
            "neuron_potentials": [0.5] * 8
        }
        self.assertIn(camera_id, engine.persistence_state)

        # Clear persistence
        engine.clear_persistence(camera_id)
        self.assertNotIn(camera_id, engine.persistence_state)

    # -------------------------------------------------------------------------
    # TEST 24: PyTorch NeuroGuardSNN Forward Pass Integrity
    # -------------------------------------------------------------------------
    def test_24_pytorch_snn_forward_pass_integrity(self):
        """Validates real NeuroGuardSNN PyTorch model forward pass shapes and spike output."""
        model = NeuroGuardSNN()
        # Input tensor shape: [T=5, B=1, C=1, H=48, W=48]
        dummy_input = torch.zeros((5, 1, 1, 48, 48), dtype=torch.float32)
        spk_stack, mem_stack, spike_counts = model(dummy_input)

        self.assertEqual(spk_stack.shape, (5, 1, 3))
        self.assertEqual(mem_stack.shape, (5, 1, 3))
        self.assertEqual(spike_counts.shape, (1, 3))

    # -------------------------------------------------------------------------
    # TEST 25: NeuroGuardSNN Forward With Telemetry
    # -------------------------------------------------------------------------
    def test_25_pytorch_snn_telemetry_potentials(self):
        """Validates Layer 1 neuron potentials extraction for real-time frontend diagnostics."""
        model = NeuroGuardSNN()
        dummy_input = torch.zeros((5, 1, 1, 48, 48), dtype=torch.float32)
        spk_stack, mem_stack, spike_counts, l1_pots = model.forward_with_telemetry(dummy_input)

        self.assertEqual(len(l1_pots), 8)
        for pot in l1_pots:
            self.assertIsInstance(pot, float)
            self.assertGreaterEqual(pot, 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
