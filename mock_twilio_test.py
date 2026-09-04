import asyncio

import backend.alerts as a
import pytest


@pytest.mark.asyncio
async def test():
    # Mock Twilio responses — NO real SMS or call will be made.
    a.twilio_sms_service.send_intrusion_alert = (
        lambda *args: "MOCK_SMS_SID"
    )

    a.twilio_voice_service.make_intrusion_call = (
        lambda *args: "MOCK_VOICE_SID"
    )

    result = await a.alert_manager.dispatch_alert(
        camera_id="CAM-01",
        camera_name="Test Camera",
        label="Human",
        confidence=0.95,
        evidence_url="/test/evidence.mp4",
        metadata={"test": True},
        force=True,
    )

    print("SMS sent:", result["channels_sent"]["sms"])
    print("Voice sent:", result["channels_sent"]["voice"])
    print(
        "SMS SID:",
        result["notification_details"]["sms_sid"]
    )
    print(
        "Voice SID:",
        result["notification_details"]["voice_sid"]
    )


if __name__ == "__main__":
    asyncio.run(test())