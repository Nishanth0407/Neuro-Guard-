import time
import asyncio
from typing import Dict, Any, List, Optional
from config import settings
from database import db

class AlertManager:
    """
    Multi-channel Alert Dispatcher with Per-Camera Debounce / Cooldown:
    - 10-second Cooldown timer per camera ID to prevent notification flooding
    - Web Application Audio Alarm & WebSocket broadcast
    - Email Alerts (SMTP simulation)
    - SMS Alerts (Twilio simulation)
    """
    def __init__(self, cooldown_duration: float = 10.0):
        self.active_websockets: List[Any] = []
        self.last_alert_times: Dict[str, float] = {} # camera_id -> monotonic timestamp
        self.cooldown_duration: float = cooldown_duration

    def register_websocket(self, ws: Any):
        if ws not in self.active_websockets:
            self.active_websockets.append(ws)

    def remove_websocket(self, ws: Any):
        try:
            self.active_websockets.remove(ws)
        except (ValueError, KeyError, AttributeError):
            pass

    async def broadcast_ws(self, payload: Dict[str, Any]):
        for ws in list(self.active_websockets):
            try:
                await ws.send_json(payload)
            except Exception:
                self.remove_websocket(ws)

    def can_dispatch_alert(self, camera_id: str) -> bool:
        """
        Determines whether a critical alert can be dispatched for target camera
        based on the 10-second per-camera cooldown window.
        """
        last_time = self.last_alert_times.get(camera_id, 0.0)
        elapsed = time.monotonic() - last_time
        return elapsed >= self.cooldown_duration

    def reset_cooldown(self, camera_id: Optional[str] = None):
        """Resets the cooldown timer for testing or manual override."""
        if camera_id:
            self.last_alert_times.pop(camera_id, None)
        else:
            self.last_alert_times.clear()

    async def dispatch_alert(
        self,
        camera_id: str,
        camera_name: str,
        label: str,
        confidence: float,
        evidence_url: str,
        metadata: Dict[str, Any],
        force: bool = False
    ) -> Optional[Dict[str, Any]]:
        """
        Dispatches intrusion alert if not throttled by the 10-second per-camera cooldown.
        Returns the alert record if dispatched, or None if suppressed by cooldown.
        """
        # STEP 1: Alert Debounce Check
        if label == "Human" and not force:
            if not self.can_dispatch_alert(camera_id):
                elapsed = time.monotonic() - self.last_alert_times.get(camera_id, 0.0)
                remaining = max(0.0, round(self.cooldown_duration - elapsed, 1))
                print(f"[ALERT - COOLDOWN] Alert for {camera_name} ({camera_id}) suppressed. Cooldown active ({remaining}s remaining).")
                return None

        # Update last alert dispatch timestamp for target camera
        self.last_alert_times[camera_id] = time.monotonic()

        timestamp_str = time.strftime("%Y-%m-%d %H:%M:%S")
        alert_id = f"alt-{int(time.time() * 1000)}"

        alert_record = {
            "id": alert_id,
            "camera_id": camera_id,
            "camera_name": camera_name,
            "severity": "CRITICAL" if label == "Human" else "INFO",
            "type": "HUMAN_INTRUSION" if label == "Human" else "ANIMAL_MOTION",
            "message": f"🚨 CRITICAL: Unauthorized Human Intrusion detected on {camera_name} ({confidence * 100:.0f}% confidence)" if label == "Human" else f"ℹ️ Animal Motion detected on {camera_name} (Filtered out)",
            "timestamp": timestamp_str,
            "evidence_url": evidence_url,
            "confidence": confidence,
            "channels_sent": {
                "browser": True,
                "email": label == "Human",
                "sms": label == "Human"
            },
            "snn_telemetry": metadata
        }

        # Store alert in DB
        await db.log_alert(alert_record)

        # Broadcast via WebSockets to connected browsers
        await self.broadcast_ws({
            "type": "NEW_ALERT",
            "data": alert_record
        })

        # Simulate Email / SMS dispatch
        if label == "Human":
            self._send_email_notification(camera_name, timestamp_str, confidence, evidence_url)
            self._send_sms_notification(camera_name, timestamp_str)

        return alert_record

    def _send_email_notification(self, camera_name: str, timestamp: str, confidence: float, evidence_url: str):
        print(f"[ALERT - EMAIL] Sent intrusion alert to {settings.ALERT_RECIPIENT_EMAIL} for {camera_name} at {timestamp}")

    def _send_sms_notification(self, camera_name: str, timestamp: str):
        print(f"[ALERT - SMS] Sent Twilio SMS to {settings.ALERT_PHONE_NUMBER}: Intrusion at {camera_name} ({timestamp})")

alert_manager = AlertManager()
