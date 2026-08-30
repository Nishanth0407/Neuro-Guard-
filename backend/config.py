import os
try:
    from pydantic_settings import BaseSettings
except ImportError:
    BaseSettings = object

class Settings:
    PROJECT_NAME: str = "NeuroGuard SNN Intrusion Detection System"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api/v1"
    
    # Storage settings
    DATA_DIR: str = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
    EVIDENCE_DIR: str = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "evidence"))
    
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
    TWILIO_ACCOUNT_SID: str = "AC_MOCK_TWILIO_SID_NEUROGUARD"
    TWILIO_AUTH_TOKEN: str = "MOCK_TWILIO_AUTH_TOKEN"
    TWILIO_PHONE_NUMBER: str = "+18005550199"
    ALERT_PHONE_NUMBER: str = "+18005550123"

settings = Settings()

os.makedirs(settings.DATA_DIR, exist_ok=True)
os.makedirs(settings.EVIDENCE_DIR, exist_ok=True)
