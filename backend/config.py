import os
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "NeuroGuard SNN Intrusion Detection System"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api/v1"

    # Storage settings
    DATA_DIR: str = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "data")
    )
    EVIDENCE_DIR: str = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "data", "evidence")
    )

    # Restricted Monitoring Hours (24h format HH:MM)
    RESTRICTED_START: str = "22:00"
    RESTRICTED_END: str = "06:00"

    # SNN Configuration
    SPIKE_THRESHOLD: float = 0.25
    DECAY_RATE: float = 0.8
    MIN_CONFIDENCE: float = 0.65

    # Notification Settings
    SMTP_SERVER: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SENDER_EMAIL: str = "alerts@neuroguard-ai.com"
    ALERT_RECIPIENT_EMAIL: str = "admin@security-client.com"

    # Twilio Settings
    TWILIO_ENABLED: bool = False
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_PHONE_NUMBER: str = ""
    ALERT_PHONE_NUMBER: str = ""

    # Load values from .env
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

os.makedirs(settings.DATA_DIR, exist_ok=True)
os.makedirs(settings.EVIDENCE_DIR, exist_ok=True)