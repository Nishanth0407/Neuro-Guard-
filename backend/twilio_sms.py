from typing import Optional

from twilio.rest import Client

try:
    from config import settings
except ModuleNotFoundError:
    from backend.config import settings


class TwilioSMSService:
    """Real Twilio SMS sender for NeuroGuard alerts."""

    def __init__(self):
        self.enabled = settings.TWILIO_ENABLED
        self.client: Optional[Client] = None

        if self.enabled:
            if not settings.TWILIO_ACCOUNT_SID:
                raise ValueError(
                    "TWILIO_ACCOUNT_SID is required when Twilio is enabled"
                )

            if not settings.TWILIO_AUTH_TOKEN:
                raise ValueError(
                    "TWILIO_AUTH_TOKEN is required when Twilio is enabled"
                )

            if not settings.TWILIO_PHONE_NUMBER:
                raise ValueError(
                    "TWILIO_PHONE_NUMBER is required when Twilio is enabled"
                )

            if not settings.ALERT_PHONE_NUMBER:
                raise ValueError(
                    "ALERT_PHONE_NUMBER is required when Twilio is enabled"
                )

            self.client = Client(
                settings.TWILIO_ACCOUNT_SID,
                settings.TWILIO_AUTH_TOKEN,
            )

    def send_intrusion_alert(
        self,
        camera_name: str,
        timestamp: str,
        confidence: float,
    ) -> Optional[str]:
        """
        Send an SMS through Twilio.

        During the Twilio trial, the predefined
        'sms_internal_alerts' template is used.

        Returns:
            Twilio Message SID when accepted.
            None when Twilio is disabled.
        """

        if not self.enabled:
            print("[ALERT - SMS] Twilio SMS is disabled.")
            return None

        if self.client is None:
            raise RuntimeError("Twilio SMS client is not initialized")

        # Twilio trial accounts require a predefined SMS template.
        message_body = "sms_internal_alerts"

        message = self.client.messages.create(
            body=message_body,
            from_=settings.TWILIO_PHONE_NUMBER,
            to=settings.ALERT_PHONE_NUMBER,
        )

        print("[ALERT - SMS] Twilio message accepted.")
        print(f"[ALERT - SMS] Message SID: {message.sid}")

        return message.sid


twilio_sms_service = TwilioSMSService()