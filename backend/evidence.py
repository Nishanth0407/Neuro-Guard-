import os
import time
import cv2
import numpy as np
from datetime import datetime, time as dtime
from typing import Dict, Any, List, Optional, Union, Tuple
from config import settings
from database import db

def parse_time_str(time_str: Optional[str]) -> Optional[dtime]:
    """
    Parses a 'HH:MM' string into a datetime.time object.
    Returns None if the format is invalid or out of range.
    """
    if not time_str or not isinstance(time_str, str):
        return None
    try:
        parts = time_str.strip().split(":")
        if len(parts) >= 2:
            h = int(parts[0])
            m = int(parts[1])
            if 0 <= h <= 23 and 0 <= m <= 59:
                return dtime(hour=h, minute=m)
    except Exception:
        pass
    return None

def is_within_restricted_hours(
    restricted_start: Optional[str],
    restricted_end: Optional[str],
    check_time: Optional[Union[dtime, datetime, str]] = None
) -> bool:
    """
    Evaluates whether check_time (defaults to current system time)
    falls within the configured [restricted_start, restricted_end] window.
    
    Supports:
    - Normal daytime ranges (e.g., "09:00" -> "18:00")
    - Overnight ranges (e.g., "22:00" -> "06:00")
    - 24-hour ranges (e.g., "00:00" -> "23:59" or "00:00" -> "00:00")
    - Inclusive start and end boundary checking
    - Safe fallback on missing / invalid configuration strings
    """
    if check_time is None:
        target_t = datetime.now().time()
    elif isinstance(check_time, datetime):
        target_t = check_time.time()
    elif isinstance(check_time, dtime):
        target_t = check_time
    elif isinstance(check_time, str):
        target_t = parse_time_str(check_time) or datetime.now().time()
    else:
        target_t = datetime.now().time()
        
    current = dtime(hour=target_t.hour, minute=target_t.minute)
    
    start = parse_time_str(restricted_start)
    end = parse_time_str(restricted_end)
    
    # Fallback to system defaults if missing/invalid
    if start is None:
        start = parse_time_str(getattr(settings, "RESTRICTED_START", "22:00")) or dtime(22, 0)
    if end is None:
        end = parse_time_str(getattr(settings, "RESTRICTED_END", "06:00")) or dtime(6, 0)
        
    if start == end:
        # Same start and end (e.g. 00:00 -> 00:00) represents 24h continuous restricted monitoring
        return True
    elif start < end:
        # Normal daytime range (e.g., 09:00 to 18:00)
        return start <= current <= end
    else:
        # Overnight range spanning midnight (e.g., 22:00 to 06:00)
        return current >= start or current <= end

def is_point_in_polygon(point: Tuple[float, float], polygon: List[List[Union[int, float]]]) -> bool:
    """
    Ray-casting algorithm to determine if a point (x, y) is inside or on the boundary of a polygon.
    Polygon is a list of [x, y] coordinates with at least 3 vertices.
    """
    if not polygon or len(polygon) < 3:
        return False
        
    x, y = point
    n = len(polygon)
    inside = False
    
    p1x, p1y = float(polygon[0][0]), float(polygon[0][1])
    for i in range(1, n + 1):
        p2x, p2y = float(polygon[i % n][0]), float(polygon[i % n][1])
        
        # Check boundary edge inclusion (colinearity + bounding box)
        if min(p1x, p2x) - 1e-5 <= x <= max(p1x, p2x) + 1e-5 and min(p1y, p2y) - 1e-5 <= y <= max(p1y, p2y) + 1e-5:
            cross_product = (y - p1y) * (p2x - p1x) - (x - p1x) * (p2y - p1y)
            if abs(cross_product) < 1e-4:
                return True # Exactly on the edge/vertex boundary
                
        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= xinters:
                        inside = not inside
        p1x, p1y = p2x, p2y
        
    return inside

def check_bbox_in_roi(
    bbox: Optional[List[int]],
    roi: Optional[List[List[Union[int, float]]]]
) -> Tuple[bool, bool, Tuple[float, float]]:
    """
    Evaluates whether the center of the bounding box [x, y, w, h] lies inside the ROI polygon.
    Returns: (roi_configured: bool, is_inside_roi: bool, center_point: Tuple[float, float])
    """
    if not bbox or len(bbox) < 4:
        center = (0.0, 0.0)
    else:
        x, y, w, h = bbox[:4]
        center = (float(x + w / 2.0), float(y + h / 2.0))
        
    if not roi or not isinstance(roi, list) or len(roi) < 3:
        # No specific ROI polygon configured -> entire frame monitored
        return False, True, center
        
    try:
        cleaned_polygon = []
        for pt in roi:
            if isinstance(pt, (list, tuple)) and len(pt) >= 2:
                cleaned_polygon.append([float(pt[0]), float(pt[1])])
        if len(cleaned_polygon) < 3:
            return False, True, center
            
        inside = is_point_in_polygon(center, cleaned_polygon)
        return True, inside, center
    except Exception:
        # Safe fallback on malformed ROI coordinates
        return False, True, center

class EvidenceManager:
    """
    Captures snapshot evidence, bounding box renders, timestamp metadata, and clip URLs.
    """
    def save_evidence_snapshot(
        self,
        frame: np.ndarray,
        camera_id: str,
        camera_name: str,
        label: str,
        confidence: float,
        bbox: List[int],
        snn_telemetry: Dict[str, Any],
        is_restricted_hours: bool = True,
        is_confident: bool = True,
        is_inside_roi: bool = True,
        roi_configured: bool = False,
        roi: Optional[List[List[Union[int, float]]]] = None
    ) -> Dict[str, Any]:
        
        timestamp_ts = time.time()
        timestamp_str = time.strftime("%Y-%m-%d %H:%M:%S")
        file_prefix = f"evidence_{camera_id}_{int(timestamp_ts)}"
        filename = f"{file_prefix}.jpg"
        filepath = os.path.join(settings.EVIDENCE_DIR, filename)

        # Annotate frame with bounding box, ROI polygon, and SNN bio-spike overlay
        annotated = frame.copy()
        x, y, w, h = bbox

        # Draw ROI polygon outline if configured
        if roi_configured and roi and len(roi) >= 3:
            try:
                pts = np.array(roi, np.int32).reshape((-1, 1, 2))
                cv2.polylines(annotated, [pts], isClosed=True, color=(255, 242, 0), thickness=2)
                cv2.putText(annotated, "RESTRICTED ROI ZONE", (int(roi[0][0]), max(25, int(roi[0][1]) - 8)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 242, 0), 1)
            except Exception:
                pass
        
        if label == "Human":
            if is_restricted_hours and is_confident and is_inside_roi:
                color = (0, 0, 255) # Red for confirmed intrusion inside ROI during restricted hours
                title_text = f"INTRUSION DETECTED ({confidence*100:.0f}%)"
                status_tag = "RESTRICTED ROI - CONFIRMED INTRUSION"
            elif is_restricted_hours and is_confident and not is_inside_roi:
                color = (0, 200, 255) # Amber/Yellow for outside ROI (excluded from alarm)
                title_text = f"OUTSIDE RESTRICTED ROI ({confidence*100:.0f}%)"
                status_tag = "OUTSIDE ROI (EXCLUDED)"
            elif is_restricted_hours and not is_confident:
                color = (0, 165, 255) # Orange for low-confidence motion
                min_threshold = getattr(settings, "MIN_CONFIDENCE", 0.65)
                title_text = f"UNCERTAIN MOTION ({confidence*100:.0f}% < {min_threshold*100:.0f}%)"
                status_tag = "LOW CONFIDENCE (IGNORED)"
            else:
                color = (0, 255, 255) # Yellow/Cyan for daytime activity
                title_text = f"AUTHORIZED MOTION ({confidence*100:.0f}%)"
                status_tag = "DAYTIME / AUTHORIZED"
        else:
            color = (0, 255, 0) # Green for animal/ignored
            title_text = f"ANIMAL MOTION (FILTERED {confidence*100:.0f}%)"
            status_tag = "ANIMAL EXCLUDED"

        if w > 0 and h > 0:
            cv2.rectangle(annotated, (x, y), (x + w, y + h), color, 3)
            # Center marker point
            cx, cy = int(x + w / 2), int(y + h / 2)
            cv2.circle(annotated, (cx, cy), 4, color, -1)
            cv2.putText(annotated, title_text, (x, max(30, y - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.75, color, 2)

        # HUD Overlay for SNN Metrics
        hud_text = f"SNN Engine | Spike Rate: {snn_telemetry.get('firing_rate_hz', 0)}Hz | Energy Saved: {snn_telemetry.get('energy_saved_percent', 0)}%"
        cv2.putText(annotated, hud_text, (20, annotated.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(annotated, f"Timestamp: {timestamp_str} | {camera_name} [{status_tag}]", (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2)

        # Save to disk
        cv2.imwrite(filepath, annotated)

        evidence_url = f"/api/v1/evidence/file/{filename}"

        event_record = {
            "id": file_prefix,
            "camera_id": camera_id,
            "camera_name": camera_name,
            "label": label,
            "confidence": confidence,
            "is_confident": is_confident,
            "roi_configured": roi_configured,
            "is_inside_roi": is_inside_roi,
            "bbox": bbox,
            "timestamp": timestamp_str,
            "timestamp_ts": timestamp_ts,
            "evidence_url": evidence_url,
            "snn_telemetry": snn_telemetry,
            "is_restricted_hours": is_restricted_hours
        }

        return event_record

evidence_manager = EvidenceManager()

