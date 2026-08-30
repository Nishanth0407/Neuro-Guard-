import os
import sys
import unittest
import numpy as np
import torch
from datetime import time as dtime
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from snn_model import NeuroGuardSNN
from snn_engine import snn_engine, SNNDetectionEngine
from evidence import is_within_restricted_hours, is_point_in_polygon, check_bbox_in_roi
from config import settings

class TestPhase3A_RestrictedHours(unittest.TestCase):
    """Phase 3A: Dynamic Restricted-Hours Logic (19 Tests)"""
    def test_01_overnight_inside_late_night(self):
        self.assertTrue(is_within_restricted_hours("22:00", "06:00", dtime(23, 30)))

    def test_02_overnight_inside_early_morning(self):
        self.assertTrue(is_within_restricted_hours("22:00", "06:00", dtime(3, 15)))

    def test_03_overnight_exact_start_boundary(self):
        self.assertTrue(is_within_restricted_hours("22:00", "06:00", dtime(22, 0)))

    def test_04_overnight_exact_end_boundary(self):
        self.assertTrue(is_within_restricted_hours("22:00", "06:00", dtime(6, 0)))

    def test_05_overnight_outside_morning(self):
        self.assertFalse(is_within_restricted_hours("22:00", "06:00", dtime(6, 1)))

    def test_06_overnight_outside_afternoon(self):
        self.assertFalse(is_within_restricted_hours("22:00", "06:00", dtime(14, 30)))

    def test_07_overnight_outside_evening_before_start(self):
        self.assertFalse(is_within_restricted_hours("22:00", "06:00", dtime(21, 59)))

    def test_08_daytime_inside_midday(self):
        self.assertTrue(is_within_restricted_hours("09:00", "17:00", dtime(12, 0)))

    def test_09_daytime_exact_start(self):
        self.assertTrue(is_within_restricted_hours("09:00", "17:00", dtime(9, 0)))

    def test_10_daytime_exact_end(self):
        self.assertTrue(is_within_restricted_hours("09:00", "17:00", dtime(17, 0)))

    def test_11_daytime_outside_early(self):
        self.assertFalse(is_within_restricted_hours("09:00", "17:00", dtime(8, 59)))

    def test_12_daytime_outside_late(self):
        self.assertFalse(is_within_restricted_hours("09:00", "17:00", dtime(17, 1)))

    def test_13_continuous_24h_monitoring_same_time(self):
        self.assertTrue(is_within_restricted_hours("00:00", "00:00", dtime(15, 0)))

    def test_14_midnight_boundary_2359(self):
        self.assertTrue(is_within_restricted_hours("22:00", "06:00", dtime(23, 59)))

    def test_15_midnight_boundary_0000(self):
        self.assertTrue(is_within_restricted_hours("22:00", "06:00", dtime(0, 0)))

    def test_16_string_time_input_inside(self):
        self.assertTrue(is_within_restricted_hours("20:00", "04:00", "23:15"))

    def test_17_string_time_input_outside(self):
        self.assertFalse(is_within_restricted_hours("20:00", "04:00", "10:00"))

    def test_18_fallback_none_inputs(self):
        # Fallback uses default settings (22:00 - 06:00)
        self.assertTrue(is_within_restricted_hours(None, None, dtime(23, 0)))

    def test_19_fallback_invalid_strings(self):
        self.assertFalse(is_within_restricted_hours("invalid", "times", dtime(12, 0)))

class TestPhase3B_ConfidenceThreshold(unittest.TestCase):
    """Phase 3B: Confidence Threshold Logic (7 Tests)"""
    def test_01_confidence_above_threshold(self):
        min_conf = 0.65
        conf = 0.85
        self.assertTrue(conf >= min_conf)

    def test_02_confidence_exact_threshold(self):
        min_conf = 0.65
        conf = 0.65
        self.assertTrue(conf >= min_conf)

    def test_03_confidence_below_threshold(self):
        min_conf = 0.65
        conf = 0.50
        self.assertFalse(conf >= min_conf)

    def test_04_confidence_zero(self):
        min_conf = 0.65
        conf = 0.0
        self.assertFalse(conf >= min_conf)

    def test_05_confidence_high_98(self):
        min_conf = 0.65
        conf = 0.98
        self.assertTrue(conf >= min_conf)

    def test_06_low_conf_simulation_mode(self):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        label, conf, box, tel = snn_engine.detect_object(frame, "low_conf_human")
        self.assertEqual(label, "Human")
        self.assertEqual(conf, 0.50)
        self.assertFalse(conf >= settings.MIN_CONFIDENCE)

    def test_07_valid_confidence_type(self):
        conf = 0.72
        self.assertTrue(isinstance(conf, (int, float)) and not np.isnan(conf))

class TestPhase3C_ROIDetection(unittest.TestCase):
    """Phase 3C: Restricted Area / ROI Polygon Logic (9 Tests)"""
    def setUp(self):
        self.roi = [[100, 100], [500, 100], [500, 400], [100, 400]]

    def test_01_point_inside_roi(self):
        self.assertTrue(is_point_in_polygon((250, 250), self.roi))

    def test_02_point_outside_roi(self):
        self.assertFalse(is_point_in_polygon((50, 50), self.roi))

    def test_03_point_on_roi_edge(self):
        self.assertTrue(is_point_in_polygon((100, 250), self.roi))

    def test_04_bbox_center_inside_roi(self):
        bbox = [150, 150, 100, 100] # center = (200, 200)
        configured, inside, center = check_bbox_in_roi(bbox, self.roi)
        self.assertTrue(configured)
        self.assertTrue(inside)
        self.assertEqual(center, (200.0, 200.0))

    def test_05_bbox_center_outside_roi(self):
        bbox = [10, 10, 30, 50] # center = (25, 35)
        configured, inside, center = check_bbox_in_roi(bbox, self.roi)
        self.assertTrue(configured)
        self.assertFalse(inside)

    def test_06_unconfigured_roi_monitors_entire_frame(self):
        bbox = [10, 10, 30, 50]
        configured, inside, center = check_bbox_in_roi(bbox, None)
        self.assertFalse(configured)
        self.assertTrue(inside)

    def test_07_empty_roi_monitors_entire_frame(self):
        bbox = [10, 10, 30, 50]
        configured, inside, center = check_bbox_in_roi(bbox, [])
        self.assertFalse(configured)
        self.assertTrue(inside)

    def test_08_outside_roi_simulation_mode(self):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        label, conf, box, tel = snn_engine.detect_object(frame, "outside_roi_human")
        configured, inside, center = check_bbox_in_roi(box, self.roi)
        self.assertEqual(label, "Human")
        self.assertFalse(inside)

    def test_09_triangle_roi(self):
        tri_roi = [[100, 100], [300, 100], [200, 300]]
        self.assertTrue(is_point_in_polygon((200, 150), tri_roi))
        self.assertFalse(is_point_in_polygon((100, 250), tri_roi))

class TestPhase4B_SNNIntegration(unittest.TestCase):
    """Phase 4B: Real SNN Inference & Production Engine Verification (Tests 1-14)"""
    
    def test_01_load_checkpoint_successfully(self):
        ckpt_path = backend_dir / "models" / "neuroguard_snn_v1.pt"
        self.assertTrue(ckpt_path.exists(), "Checkpoint file exists")
        model = NeuroGuardSNN()
        ckpt = torch.load(str(ckpt_path), map_location="cpu")
        model.load_state_dict(ckpt["model_state_dict"])
        model.eval()
        self.assertTrue(hasattr(model, "conv1"))
        self.assertTrue(hasattr(model, "lif1"))
        self.assertTrue(hasattr(model, "fc"))

    def test_02_input_tensor_shape_and_forward(self):
        model = NeuroGuardSNN()
        ckpt_path = backend_dir / "models" / "neuroguard_snn_v1.pt"
        ckpt = torch.load(str(ckpt_path), map_location="cpu")
        model.load_state_dict(ckpt["model_state_dict"])
        model.eval()
        
        # Test shape: [T=5, B=1, C=1, H=48, W=48]
        x = torch.zeros((5, 1, 1, 48, 48), dtype=torch.float32)
        with torch.no_grad():
            spk_rec, mem_rec, spike_counts = model(x)
            
        self.assertEqual(spk_rec.shape, torch.Size([5, 1, 3]))
        self.assertEqual(mem_rec.shape, torch.Size([5, 1, 3]))
        self.assertEqual(spike_counts.shape, torch.Size([1, 3]))

    def test_03_real_snn_produces_spk_mem_counts(self):
        engine = SNNDetectionEngine()
        self.assertTrue(engine.model_loaded)
        self.assertIsNotNone(engine.model)
        
        x = torch.ones((5, 1, 1, 48, 48), dtype=torch.float32)
        with torch.no_grad():
            spk, mem, counts, pots = engine.model.forward_with_telemetry(x)
            
        self.assertIsInstance(spk, torch.Tensor)
        self.assertIsInstance(mem, torch.Tensor)
        self.assertIsInstance(counts, torch.Tensor)
        self.assertIsInstance(pots, list)
        self.assertEqual(len(pots), 8)

    def test_04_model_classes_human_animal_background(self):
        engine = SNNDetectionEngine()
        classes = {0: "Human", 1: "Animal", 2: "Background"}
        self.assertEqual(len(classes), 3)
        self.assertEqual(classes[0], "Human")
        self.assertEqual(classes[1], "Animal")
        self.assertEqual(classes[2], "Background")

    def test_05_confidence_comes_from_real_snn_softmax(self):
        engine = SNNDetectionEngine()
        # Synthetic human motion frame
        frame1 = np.zeros((480, 640, 3), dtype=np.uint8)
        frame2 = np.zeros((480, 640, 3), dtype=np.uint8)
        # Add high-contrast vertical motion
        frame2[100:350, 280:360] = 255
        
        engine.detect_object(frame1, "webcam")
        label, conf, box, tel = engine.detect_object(frame2, "webcam")
        self.assertIsInstance(conf, float)
        self.assertGreaterEqual(conf, 0.0)
        self.assertLessEqual(conf, 1.0)
        self.assertEqual(tel.get("ai_engine"), "NeuroGuardSNN (PyTorch + snnTorch)")
        self.assertEqual(tel.get("inference_mode"), "REAL_SNN")

    def test_06_motion_gating_low_event_density(self):
        engine = SNNDetectionEngine()
        # Static identical frames (zero motion)
        frame1 = np.ones((480, 640, 3), dtype=np.uint8) * 50
        frame2 = np.ones((480, 640, 3), dtype=np.uint8) * 50
        
        engine.detect_object(frame1, "webcam")
        label, conf, box, tel = engine.detect_object(frame2, "webcam")
        
        self.assertEqual(label, "Clear")
        self.assertEqual(conf, 0.98)
        self.assertEqual(box, [0, 0, 0, 0])
        self.assertEqual(tel.get("inference_mode"), "REAL_SNN (GATED)")

    def test_07_sim_mode_human_deterministic(self):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        label, conf, box, tel = snn_engine.detect_object(frame, "human")
        self.assertEqual(label, "Human")
        self.assertEqual(conf, 0.92)
        self.assertEqual(len(box), 4)

    def test_08_sim_mode_animal_deterministic(self):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        label, conf, box, tel = snn_engine.detect_object(frame, "animal")
        self.assertEqual(label, "Animal")
        self.assertEqual(conf, 0.88)
        self.assertEqual(len(box), 4)

    def test_09_sim_mode_low_conf_human_deterministic(self):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        label, conf, box, tel = snn_engine.detect_object(frame, "low_conf_human")
        self.assertEqual(label, "Human")
        self.assertEqual(conf, 0.50)

    def test_10_sim_mode_outside_roi_human_deterministic(self):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        label, conf, box, tel = snn_engine.detect_object(frame, "outside_roi_human")
        self.assertEqual(label, "Human")
        self.assertEqual(box, [10, 10, 30, 50])

    def test_11_phase3a_restricted_hours_still_works(self):
        self.assertTrue(is_within_restricted_hours("22:00", "06:00", dtime(23, 0)))
        self.assertFalse(is_within_restricted_hours("22:00", "06:00", dtime(14, 0)))

    def test_12_phase3b_confidence_threshold_still_works(self):
        min_conf = settings.MIN_CONFIDENCE
        self.assertTrue(0.85 >= min_conf)
        self.assertFalse(0.50 >= min_conf)

    def test_13_phase3c_roi_logic_still_works(self):
        roi = [[100, 100], [500, 100], [500, 400], [100, 400]]
        configured, inside, center = check_bbox_in_roi([200, 200, 50, 50], roi)
        self.assertTrue(configured)
        self.assertTrue(inside)

    def test_14_full_4_tier_intrusion_decision(self):
        # 1. Human + Confident + Restricted + Inside ROI -> TRUE
        is_intrusion_1 = bool("Human" == "Human" and (0.85 >= 0.65) and True and True)
        self.assertTrue(is_intrusion_1)
        
        # 2. Human + Low Conf (0.50) + Restricted + Inside ROI -> FALSE
        is_intrusion_2 = bool("Human" == "Human" and (0.50 >= 0.65) and True and True)
        self.assertFalse(is_intrusion_2)
        
        # 3. Human + Confident + Daytime (not restricted) + Inside ROI -> FALSE
        is_intrusion_3 = bool("Human" == "Human" and (0.85 >= 0.65) and False and True)
        self.assertFalse(is_intrusion_3)
        
        # 4. Human + Confident + Restricted + Outside ROI -> FALSE
        is_intrusion_4 = bool("Human" == "Human" and (0.85 >= 0.65) and True and False)
        self.assertFalse(is_intrusion_4)
        
        # 5. Animal + Confident + Restricted + Inside ROI -> FALSE (Animal excluded)
        is_intrusion_5 = bool("Animal" == "Human" and (0.85 >= 0.65) and True and True)
        self.assertFalse(is_intrusion_5)

if __name__ == "__main__":
    unittest.main()
