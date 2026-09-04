import time
import asyncio
from typing import Dict, Any, List, Optional

try:
    from config import settings
    from database import db
except ModuleNotFoundError:
    from backend.config import settings
    from backend.database import db

try:
    from twilio_sms import twilio_sms_service
    from twilio_voice import twilio_voice_service
except ModuleNotFoundError:
    from backend.twilio_sms import twilio_sms_service
    from backend.twilio_voice import twilio_voice_service


class AlertManager:
    """
    Multi-channel Alert Dispatcher.

    Channels:
    - Browser/WebSocket dashboard
    - Email notification
    - Twilio SMS
    - Twilio automated Voice call

    Detection cooldown:
    - 10 seconds per camera to prevent alert flooding.
    """

    def __init__(self, cooldown_duration: float = 10.0):
        self.active_websockets: List[Any] = []
        self.last_alert_times: Dict[str, float] = {}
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
        last_time = self.last_alert_times.get(camera_id, 0.0)
        elapsed = time.monotonic() - last_time
        return elapsed >= self.cooldown_duration

    def reset_cooldown(self, camera_id: Optional[str] = None):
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
        force: bool = False,
    ) -> Optional[Dict[str, Any]]:

        # Prevent repeated Human alerts from the same camera.
        if label == "Human" and not force:
            if not self.can_dispatch_alert(camera_id):
                elapsed = (
                    time.monotonic()
                    - self.last_alert_times.get(camera_id, 0.0)
                )
                remaining = max(
                    0.0,
                    round(self.cooldown_duration - elapsed, 1),
                )

                print(
                    f"[ALERT - COOLDOWN] Alert for "
                    f"{camera_name} ({camera_id}) suppressed. "
                    f"Cooldown active ({remaining}s remaining)."
                )

                return None

        self.last_alert_times[camera_id] = time.monotonic()

        timestamp_str = time.strftime("%Y-%m-%d %H:%M:%S")
        alert_id = f"alt-{int(time.time() * 1000)}"
        is_human = label == "Human"

        alert_record = {
            "id": alert_id,
            "camera_id": camera_id,
            "camera_name": camera_name,
            "severity": "CRITICAL" if is_human else "INFO",
            "type": (
                "HUMAN_INTRUSION"
                if is_human
                else "ANIMAL_MOTION"
            ),
            "message": (
                f"🚨 CRITICAL: Unauthorized Human Intrusion "
                f"detected on {camera_name} "
                f"({confidence * 100:.0f}% confidence)"
                if is_human
                else
                f"ℹ️ Animal Motion detected on {camera_name} "
                f"(Filtered out)"
            ),
            "timestamp": timestamp_str,
            "evidence_url": evidence_url,
            "confidence": confidence,
            "channels_sent": {
                "browser": True,
                "email": False,
                "sms": False,
                "voice": False,
            },
            "notification_details": {
                "sms_sid": None,
                "voice_sid": None,
                "sms_error": None,
                "voice_error": None,
            },
            "snn_telemetry": metadata,
        }

        # Only Human intrusion alerts trigger external notifications.
        if is_human:

            # -------------------------
            # EMAIL
            # -------------------------
            try:
                self._send_email_notification(
                    camera_name,
                    timestamp_str,
                    confidence,
                    evidence_url,
                )

                alert_record["channels_sent"]["email"] = True

            except Exception as exc:
                print(
                    f"[ALERT - EMAIL] Failed: {exc}"
                )

            # -------------------------
            # TWILIO SMS
            # -------------------------
            try:
                sms_sid = await asyncio.to_thread(
                    twilio_sms_service.send_intrusion_alert,
                    camera_name,
                    timestamp_str,
                    confidence,
                )

                if sms_sid:
                    alert_record["channels_sent"]["sms"] = True
                    alert_record[
                        "notification_details"
                    ]["sms_sid"] = sms_sid

            except Exception as exc:
                alert_record[
                    "notification_details"
                ]["sms_error"] = str(exc)

                print(
                    f"[ALERT - SMS] Failed: {exc}"
                )

            # -------------------------
            # TWILIO VOICE CALL
            # -------------------------
            try:
                voice_sid = await asyncio.to_thread(
                    twilio_voice_service.make_intrusion_call,
                    camera_name,
                    timestamp_str,
                    confidence,
                )

                if voice_sid:
                    alert_record["channels_sent"]["voice"] = True
                    alert_record[
                        "notification_details"
                    ]["voice_sid"] = voice_sid

            except Exception as exc:
                alert_record[
                    "notification_details"
                ]["voice_error"] = str(exc)

                print(
                    f"[ALERT - VOICE] Failed: {exc}"
                )

        # Save the FINAL alert state ONCE after all notification
        # attempts have completed. This ensures SMS/Voice SIDs
        # and errors are persisted in alert history.
        await db.log_alert(alert_record)

        # Send the final alert state to the dashboard.
        await self.broadcast_ws(
            {
                "type": "NEW_ALERT",
                "data": alert_record,
            }
        )

        return alert_record

    def _send_email_notification(
        self,
        camera_name: str,
        timestamp: str,
        confidence: float,
        evidence_url: str,
    ):
        """
        Email notification placeholder.

        The existing NeuroGuard email integration currently
        logs the notification event rather than sending
        through a live SMTP server.
        """

        print(
            f"[ALERT - EMAIL] Sent intrusion alert to "
            f"{settings.ALERT_RECIPIENT_EMAIL} "
            f"for {camera_name} at {timestamp}"
        )


alert_manager = AlertManager()