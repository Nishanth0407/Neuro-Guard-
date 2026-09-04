from typing import Optional

from twilio.rest import Client

try:
    from config import settings
except ModuleNotFoundError:
    from backend.config import settings


class TwilioVoiceService:
    """Twilio Voice caller for NeuroGuard alerts."""

    TRIAL_VOICE_TEMPLATE = (
        "https://webhooks.twilio.com/v1/Voice/Template/"
        "voice_text_to_speech"
    )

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

    def make_intrusion_call(
        self,
        camera_name: str,
        timestamp: str,
        confidence: float,
    ) -> Optional[str]:
        """
        Make a Twilio Voice call.

        During the Twilio trial, the approved text-to-speech
        template endpoint is used.
        """

        if not self.enabled:
            print("[ALERT - VOICE] Twilio voice calling is disabled.")
            return None

        if self.client is None:
            raise RuntimeError(
                "Twilio Voice client is not initialized"
            )

        call = self.client.calls.create(
            to=settings.ALERT_PHONE_NUMBER,
            from_=settings.TWILIO_PHONE_NUMBER,
            url=self.TRIAL_VOICE_TEMPLATE,
        )

        print("[ALERT - VOICE] Twilio call accepted.")
        print(f"[ALERT - VOICE] Call SID: {call.sid}")

        return call.sid


twilio_voice_service = TwilioVoiceService()