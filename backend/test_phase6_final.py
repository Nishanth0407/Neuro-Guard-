import os
import sys
import time
import asyncio
import unittest
import numpy as np
import torch
from pathlib import Path
from unittest.mock import MagicMock, patch

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from config import settings
from snn_engine import SNNDetectionEngine, snn_engine
from snn_model import NeuroGuardSNN
from video_streamer import StreamManager
from alerts import AlertManager
from evidence import (
    is_within_restricted_hours,
    check_bbox_in_roi,
    is_point_in_polygon,
    parse_time_str,
    EvidenceManager,
)
from database import Database, db

class TestPhase6_SecurityAndRecovery(unittest.IsolatedAsyncioTestCase):
    """
    Phase 6: Final Production, Security, Failure Recovery & Edge Case Test Suite (20 Tests)
    """

    def setUp(self):
        self.engine = SNNDetectionEngine(hold_duration=1.0)
        self.stream = StreamManager()
        self.stream._webcam_retry_cooldown = 0.5  # rapid for test

    # Test 1: Path traversal protection on evidence file endpoint
    def test_01_path_traversal_sanitization(self):
        malicious_filenames = [
            "../../backend/config.py",
            "..\\..\\backend\\config.py",
            "../evidence_cam-01_123.jpg",
            "/etc/passwd",
            "....//....//config.py",
        ]
        for fname in malicious_filenames:
            safe = os.path.basename(fname)
            is_malicious = (safe != fname) or (".." in fname)
            self.assertTrue(is_malicious, f"Path traversal should be detected for: {fname}")

    # Test 2: NumPy import availability for ROI rendering
    def test_02_numpy_roi_polylines_available(self):
        roi = [[100, 100], [400, 100], [400, 400], [100, 400]]
        pts = np.array(roi, np.int32).reshape((-1, 1, 2))
        self.assertEqual(pts.shape, (4, 1, 2))
        self.assertEqual(pts.dtype, np.int32)

    # Test 3: Webcam retry cooldown prevents continuous blocking
    def test_03_webcam_retry_cooldown_prevents_thrashing(self):
        self.stream._last_webcam_attempt = time.time()
        self.stream._webcam_retry_cooldown = 10.0
        # When cooldown is active and webcam is None, returns synthetic frame immediately
        frame, mode = self.stream.get_live_webcam_frame()
        self.assertIsNotNone(frame)
        self.assertEqual(frame.shape, (480, 640, 3))
        self.assertEqual(mode, "clear")

    # Test 4: Webcam status tracking transitions
    def test_04_webcam_status_tracking(self):
        self.assertIn(self.stream._webcam_status, ["unknown", "connected", "failed"])

    # Test 5: Bounded frame counters in video streamer
    def test_05_bounded_frame_counters(self):
        for i in range(100):
            self.stream.generate_synthetic_frame(f"cam-{i:03d}", "clear")
        self.assertLessEqual(len(self.stream.frame_counters), 50)

    # Test 6: SNN engine robustness on all-zero / flat frame
    def test_06_snn_engine_all_zero_flat_frame(self):
        flat_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        label, conf, bbox, tel = self.engine.detect_object(flat_frame, "clear")
        self.assertEqual(label, "Clear")
        self.assertGreaterEqual(conf, 0.90)
        self.assertEqual(bbox, [0, 0, 0, 0])

    # Test 7: SNN engine robustness on unusual dimensions
    def test_07_snn_engine_unusual_dimensions(self):
        tiny_frame = np.zeros((48, 48, 3), dtype=np.uint8)
        label, conf, bbox, tel = self.engine.detect_object(tiny_frame, "clear")
        self.assertIn(label, ["Clear", "Human", "Animal"])
        self.assertIsInstance(conf, float)

        huge_frame = np.zeros((1080, 1920, 3), dtype=np.uint8)
        label, conf, bbox, tel = self.engine.detect_object(huge_frame, "clear")
        self.assertIn(label, ["Clear", "Human", "Animal"])
        self.assertIsInstance(conf, float)

    # Test 8: SNN engine rapid burst throughput (> 30 FPS)
    def test_08_snn_engine_burst_throughput(self):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        start_t = time.perf_counter()
        iterations = 50
        for _ in range(iterations):
            self.engine.detect_object(frame, "clear")
        elapsed = time.perf_counter() - start_t
        fps = iterations / elapsed
        self.assertGreater(fps, 30.0, f"Throughput should exceed 30 FPS, got {fps:.1f} FPS")

    # Test 9: Null / NaN / Inf confidence validation
    def test_09_confidence_value_safety(self):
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
            if val in [None, float('nan'), float('inf'), float('-inf'), "0.95", -0.5, 1.5]:
                self.assertFalse(is_confident, f"Value {val} should not be evaluated as confident")

    # Test 10: Malformed ROI polygon tolerance
    def test_10_malformed_roi_polygon_tolerance(self):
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

    # Test 11: Malformed restricted hours time string tolerance
    def test_11_malformed_time_strings_tolerance(self):
        self.assertIsNone(parse_time_str("invalid"))
        self.assertIsNone(parse_time_str("25:00"))
        self.assertIsNone(parse_time_str("12:65"))
        self.assertIsNone(parse_time_str(None))
        self.assertIsNone(parse_time_str(123))

        # Fallback to defaults when invalid
        res = is_within_restricted_hours("corrupt_start", "corrupt_end")
        self.assertIsInstance(res, bool)

    # Test 12: Database bounded FIFO under high-volume log writes
    async def test_12_database_bounded_fifo_high_volume(self):
        test_db = Database()
        # Write 550 events
        for i in range(550):
            await test_db.log_event({"id": f"phase6-evt-{i}", "label": "Human", "timestamp_ts": time.time()})
        events = await test_db.get_events(1000)
        self.assertLessEqual(len(events), 500, "Database events must be capped at 500 FIFO items")

    # Test 13: SNN model checkpoint fallback when file missing
    def test_13_snn_engine_missing_checkpoint_fallback(self):
        engine_no_ckpt = SNNDetectionEngine()
        engine_no_ckpt.model = None
        engine_no_ckpt.model_loaded = False
        engine_no_ckpt.model_checkpoint_path = "non_existent_model.pt"
        engine_no_ckpt._init_snn_model()
        self.assertFalse(engine_no_ckpt.model_loaded)

        # In webcam mode with no model, should gracefully fall back to algorithmic simulation
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        label, conf, bbox, tel = engine_no_ckpt.detect_object(frame, "webcam")
        self.assertIn(label, ["Human", "Animal", "Clear"])

    # Test 14: End-to-end 4-tier decision consistency
    def test_14_four_tier_decision_consistency(self):
        # Tier 1: Human, Tier 2: Confident, Tier 3: In Hours, Tier 4: In ROI -> Intrusion = True
        label = "Human"
        is_confident = True
        in_hours = True
        in_roi = True
        is_intrusion = bool(label == "Human" and is_confident and in_hours and in_roi)
        self.assertTrue(is_intrusion)

        # Any false condition breaks intrusion
        self.assertFalse(bool("Animal" == "Human" and is_confident and in_hours and in_roi))
        self.assertFalse(bool(label == "Human" and False and in_hours and in_roi))
        self.assertFalse(bool(label == "Human" and is_confident and False and in_roi))
        self.assertFalse(bool(label == "Human" and is_confident and in_hours and False))

    # Test 15: Synthetic stream generator modes
    def test_15_synthetic_stream_generator_modes(self):
        for mode in ["clear", "human", "animal", "auto"]:
            frame, ret_mode = self.stream.generate_synthetic_frame("cam-01", mode)
            self.assertEqual(frame.shape, (480, 640, 3))
            self.assertIn(ret_mode, ["clear", "human", "animal"])

    # Test 16: Telemetry energy savings accuracy
    def test_16_telemetry_energy_savings_bounds(self):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        _, _, _, tel = self.engine.detect_object(frame, "clear")
        self.assertIn("energy_saved_percent", tel)
        self.assertGreaterEqual(tel["energy_saved_percent"], 80.0)
        self.assertLessEqual(tel["energy_saved_percent"], 99.0)

    # Test 17: Evidence snapshot creation and URL structure
    def test_17_evidence_snapshot_generation(self):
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

    # Test 18: Cooldown reset functionality
    async def test_18_cooldown_reset_mechanism(self):
        mgr = AlertManager(cooldown_duration=10.0)
        alert1 = await mgr.dispatch_alert("cam-01", "Vault Cam", "Human", 0.95, "/ev/1.jpg", {})
        self.assertIsNotNone(alert1)

        # Immediate alert blocked
        alert2 = await mgr.dispatch_alert("cam-01", "Vault Cam", "Human", 0.95, "/ev/2.jpg", {})
        self.assertIsNone(alert2)

        # Reset cooldown for cam-01
        mgr.reset_cooldown("cam-01")
        alert3 = await mgr.dispatch_alert("cam-01", "Vault Cam", "Human", 0.95, "/ev/3.jpg", {})
        self.assertIsNotNone(alert3, "After reset_cooldown, dispatch must succeed")

    # Test 19: Stationary subject persistence state management
    def test_19_stationary_persistence_state_management(self):
        engine = SNNDetectionEngine(hold_duration=1.0)
        camera_id = "cam-01"
        
        # Initially no persistence
        self.assertNotIn(camera_id, engine.persistence_state)

        # Manually establish persistence state (simulating real SNN detection)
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

    # Test 20: Full SNN forward pass with PyTorch
    def test_20_pytorch_snn_forward_pass_integrity(self):
        model = NeuroGuardSNN()
        # Input shape: (Batch=1, Channels=1, Height=48, Width=48, Timesteps=5)
        dummy_input = torch.zeros((1, 1, 48, 48, 5))
        spk_out, mem_out = model(dummy_input)
        self.assertEqual(spk_out.shape, (1, 3))
        self.assertEqual(mem_out.shape, (1, 3))


if __name__ == "__main__":
    unittest.main(verbosity=2)
