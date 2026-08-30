import cv2
import time
import asyncio
import numpy as np
import random
from typing import Dict, Any, Generator, Tuple
from snn_engine import snn_engine

class StreamManager:
    """
    Manages live physical USB/laptop webcams and RTSP surveillance feeds,
    with a synthetic simulation engine fallback for offline demonstration.
    """
    def __init__(self):
        self.frame_counters: Dict[str, int] = {}
        self.webcam_cap = None
        self.active_cam_index = 0
        # Webcam auto-recovery: 30-second cooldown between retry attempts
        self._webcam_retry_cooldown: float = 30.0
        self._last_webcam_attempt: float = 0.0
        self._webcam_retry_count: int = 0
        self._webcam_status: str = "unknown"  # unknown | connected | failed

    def _init_webcam(self) -> bool:
        """
        Sequentially tests camera index 0, 1, 2 with Windows DirectShow (cv2.CAP_DSHOW)
        to lock onto physical laptop/USB camera.
        """
        for idx in range(3):
            try:
                cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW if cv2.os.name == 'nt' else cv2.CAP_ANY)
                if cap.isOpened():
                    ret, test_frame = cap.read()
                    if ret and test_frame is not None:
                        self.webcam_cap = cap
                        self.active_cam_index = idx
                        print(f"[NEUROGUARD] Successfully locked onto physical webcam index #{idx}")
                        return True
                    cap.release()
            except Exception as e:
                print(f"[NEUROGUARD] Testing webcam #{idx} failed:", e)
        return False

    def get_live_webcam_frame(self) -> Tuple[np.ndarray, str]:
        """
        Captures real-time frames from your physical laptop/USB webcam.
        Includes auto-recovery with 30-second retry cooldown on failure.
        """
        try:
            if self.webcam_cap is None or not self.webcam_cap.isOpened():
                # Enforce retry cooldown to avoid blocking every frame request
                elapsed = time.time() - self._last_webcam_attempt
                if self._last_webcam_attempt > 0 and elapsed < self._webcam_retry_cooldown:
                    return self.generate_synthetic_frame("cam-03", "clear")
                
                self._last_webcam_attempt = time.time()
                self._webcam_retry_count += 1
                success = self._init_webcam()
                if not success:
                    self._webcam_status = "failed"
                    print(f"[NEUROGUARD] Webcam init failed (attempt #{self._webcam_retry_count}). Next retry in {self._webcam_retry_cooldown}s.")
                    # If physical webcam cannot be accessed, fall back to clear synthetic frame
                    return self.generate_synthetic_frame("cam-03", "clear")
                else:
                    self._webcam_status = "connected"
                    self._webcam_retry_count = 0

            if self.webcam_cap and self.webcam_cap.isOpened():
                ret, frame = self.webcam_cap.read()
                if ret and frame is not None:
                    frame = cv2.resize(frame, (640, 480))
                    ts = time.strftime("%Y-%m-%d %H:%M:%S")
                    cv2.putText(frame, f"LIVE LAPTOP WEBCAM #{self.active_cam_index} | {ts} | SNN ENGINE ACTIVE", 
                                (20, 460), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
                    self._webcam_status = "connected"
                    return frame, "webcam"
                else:
                    # Frame read failed — webcam may have disconnected
                    self._webcam_status = "failed"
                    self._last_webcam_attempt = time.time()
                    try:
                        self.webcam_cap.release()
                    except Exception:
                        pass
                    self.webcam_cap = None
                    print(f"[NEUROGUARD] Webcam frame read failed. Releasing and scheduling retry.")
        except Exception as e:
            self._webcam_status = "failed"
            print("Webcam capture error:", e)

        return self.generate_synthetic_frame("cam-03", "clear")

    def generate_synthetic_frame(self, camera_id: str, mode: str = "auto") -> Tuple[np.ndarray, str]:
        """
        Generates realistic high-contrast surveillance scene with dynamic objects
        (human intruders, animals, or clear night mode).
        """
        width, height = 640, 480
        frame = np.zeros((height, width, 3), dtype=np.uint8)

        count = self.frame_counters.get(camera_id, 0) + 1
        self.frame_counters[camera_id] = count

        # Bound frame_counters to max 50 entries (prevent unbounded growth)
        if len(self.frame_counters) > 50:
            oldest_key = next(iter(self.frame_counters))
            del self.frame_counters[oldest_key]

        # Gradient dark room effect
        for y in range(height):
            v = int(20 + 15 * (y / height))
            frame[y, :] = (v, v + 5, v + 15)

        # Grid guidelines
        for x in range(0, width, 80):
            cv2.line(frame, (x, 0), (x, height), (35, 45, 55), 1)
        for y in range(0, height, 60):
            cv2.line(frame, (0, y), (width, y), (35, 45, 55), 1)

        # Mode determination
        cycle = count % 150
        if mode == "auto":
            if cycle < 50:
                motion_type = "clear"
            elif cycle < 100:
                motion_type = "human"
            else:
                motion_type = "animal"
        else:
            motion_type = mode

        # Render Motion Objects
        if motion_type == "human":
            pos_x = int(100 + (cycle % 50) * 8.0)
            pos_y = 120
            # Human Head & Torso Silhouette
            cv2.circle(frame, (pos_x + 50, pos_y + 30), 20, (180, 190, 210), -1)
            cv2.rectangle(frame, (pos_x + 20, pos_y + 50), (pos_x + 80, pos_y + 220), (160, 170, 190), -1)
            cv2.rectangle(frame, (pos_x + 25, pos_y + 220), (pos_x + 48, pos_y + 310), (140, 150, 170), -1)
            cv2.rectangle(frame, (pos_x + 52, pos_y + 220), (pos_x + 75, pos_y + 310), (140, 150, 170), -1)
            cv2.putText(frame, "TARGET: RESTRICTED HUMAN INTRUDER", (50, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            
        elif motion_type == "animal":
            pos_x = int(450 - (cycle % 50) * 7.0)
            pos_y = 320
            cv2.ellipse(frame, (pos_x + 60, pos_y + 40), (50, 25), 0, 0, 360, (120, 140, 130), -1)
            cv2.circle(frame, (pos_x + 10, pos_y + 30), 18, (130, 150, 140), -1)
            for leg_x in [pos_x + 25, pos_x + 45, pos_x + 75, pos_x + 95]:
                cv2.line(frame, (leg_x, pos_y + 60), (leg_x, pos_y + 90), (110, 130, 120), 4)
            cv2.putText(frame, "TARGET: EXCLUDED ANIMAL MOTION", (50, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        else:
            cv2.putText(frame, "STATUS: PERIMETER CLEAR (RESTRICTED HOURS)", (50, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 1)

        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(frame, f"CAM ID: {camera_id.upper()} | {ts} | SNN EVENT ENGINE ACTIVE", 
                    (20, height - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1)

        return frame, motion_type

stream_manager = StreamManager()
