# 🔌 NeuroGuard: Step-by-Step Integration & Deployment Guide

This guide provides step-by-step instructions for integrating **NeuroGuard** with real-world security infrastructure: physical CCTV/IP cameras, live SMS/Email alert gateways, MongoDB databases, and Firebase Cloud Messaging.

---

## 📸 Step 1: Integrating Real CCTV / IP Cameras & Webcams

NeuroGuard works with any camera that produces an **RTSP stream**, **USB Webcam**, or **HTTP stream**.

### 1.1 USB / Integrated Laptop Webcams
In `neuroguard/backend/video_streamer.py`, update `VideoCapture` to connect to your local webcam index (usually `0` or `1`):

```python
import cv2

# Connect to physical USB webcam 0
cap = cv2.VideoCapture(0)
```

### 1.2 IP Cameras & CCTV (RTSP Stream)
To connect an enterprise Hikvision, Dahua, Axis, or Reolink CCTV camera:
1. Locate your camera's RTSP URL (e.g., `rtsp://admin:password@192.168.1.50:554/h264Preview_01_main`).
2. Update `backend/video_streamer.py` or use the **Camera Manager UI** on the frontend (`http://localhost:5173`) to add the stream:

```python
# Connect to RTSP CCTV stream
rtsp_url = "rtsp://admin:YourPassword@192.168.1.50:554/streaming/channels/101"
cap = cv2.VideoCapture(rtsp_url)
```

### 1.3 Pre-Recorded Video Uploads for Testing
You can also pass path to an `.mp4` or `.avi` surveillance file:
```python
cap = cv2.VideoCapture("C:/surveillance_samples/vault_night_test.mp4")
```

---

## 📱 Step 2: Integrating Live SMS (Twilio) & Email (Gmail SMTP) Alerts

To receive **real SMS** on your phone and **real Email** notifications whenever an intruder is detected:

### 2.1 Live Twilio SMS Integration
1. Sign up at [Twilio.com](https://www.twilio.com) and retrieve your **Account SID**, **Auth Token**, and **Twilio Phone Number**.
2. Open [`neuroguard/backend/config.py`](file:///c:/Users/ANURADHA/Downloads/openremote-master/neuroguard/backend/config.py) and fill in your credentials:

```python
TWILIO_ACCOUNT_SID = "ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
TWILIO_AUTH_TOKEN = "your_actual_twilio_auth_token"
TWILIO_PHONE_NUMBER = "+18005550199"       # Your Twilio Number
ALERT_PHONE_NUMBER = "+19876543210"        # Your Personal Phone Number
```

3. In [`neuroguard/backend/alerts.py`](file:///c:/Users/ANURADHA/Downloads/openremote-master/neuroguard/backend/alerts.py), activate the Twilio REST client:

```python
from twilio.rest import Client

def _send_sms_notification(self, camera_name: str, timestamp: str):
    client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
    message = client.messages.create(
        body=f"🚨 NEUROGUARD CRITICAL ALARM: Human Intrusion detected on {camera_name} at {timestamp}!",
        from_=settings.TWILIO_PHONE_NUMBER,
        to=settings.ALERT_PHONE_NUMBER
    )
    print(f"SMS Sent! SID: {message.sid}")
```

### 2.2 Live Email SMTP Integration (Gmail / Outlook / Custom SMTP)
1. Generate a Gmail **App Password** from Google Security Account settings.
2. In `backend/config.py`:
```python
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SENDER_EMAIL = "your_security_system@gmail.com"
SENDER_PASSWORD = "xxxx xxxx xxxx xxxx" # App Password
ALERT_RECIPIENT_EMAIL = "chief_security_officer@company.com"
```
3. In `backend/alerts.py`, uncomment standard Python `smtplib`:
```python
import smtplib
from email.mime.text import MIMEText

def _send_email_notification(self, camera_name: str, timestamp: str, confidence: float, evidence_url: str):
    msg = MIMEText(f"CRITICAL: Unauthorized Human Intruder detected on {camera_name} at {timestamp} ({confidence*100:.0f}% confidence).")
    msg['Subject'] = f"🚨 NEUROGUARD ALARM: {camera_name}"
    msg['From'] = settings.SENDER_EMAIL
    msg['To'] = settings.ALERT_RECIPIENT_EMAIL

    with smtplib.SMTP(settings.SMTP_SERVER, settings.SMTP_PORT) as server:
        server.starttls()
        server.login(settings.SENDER_EMAIL, settings.SENDER_PASSWORD)
        server.send_message(msg)
```

---

## 🗄️ Step 3: Integrating MongoDB / MongoDB Atlas Database

NeuroGuard includes an automatic zero-setup JSON/SQLite fallback. To connect to a enterprise **MongoDB Atlas Cloud** cluster or local MongoDB service:

1. Install `motor` (Async MongoDB Driver for Python):
```cmd
py -3 -m pip install motor pymongo
```
2. In `backend/config.py`, add your connection string:
```python
MONGODB_URI = "mongodb+srv://admin:Password123@cluster0.mongodb.net/neuroguard?retryWrites=true&w=majority"
```
3. In `backend/database.py`, toggle `MotorClient`:
```python
from motor.motor_asyncio import AsyncIOMotorClient

client = AsyncIOMotorClient(settings.MONGODB_URI)
db = client.neuroguard
cameras_collection = db["cameras"]
events_collection = db["events"]
alerts_collection = db["alerts"]
```

---

## 🔔 Step 4: Integrating Firebase Cloud Messaging (Browser & Mobile Push)

For instant browser/mobile push notifications:

1. Go to [Firebase Console](https://console.firebase.google.com/), create a project, and download `firebase-messaging-sw.js` and Service Account Credentials `serviceAccountKey.json`.
2. Save `serviceAccountKey.json` inside `neuroguard/backend/`
3. Install `firebase-admin`:
```cmd
py -3 -m pip install firebase-admin
```
4. In `backend/alerts.py`:
```python
import firebase_admin
from firebase_admin import credentials, messaging

cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)

def send_firebase_push(token: str, title: str, body: str):
    message = messaging.Message(
        notification=messaging.Notification(title=title, body=body),
        token=token,
    )
    response = messaging.send(message)
    print('Firebase Push Sent:', response)
```

---

## ⚡ Step 5: Deployment on Edge Hardware (Jetson Nano / Raspberry Pi 4/5)

To run NeuroGuard directly on low-power edge surveillance boxes:

1. Flash Linux (Ubuntu LTS / Jetpack) on Jetson Nano or Raspberry Pi.
2. Install Python OpenCV and PyTorch SNN dependencies:
```bash
sudo apt-get update && sudo apt-get install -y python3-opencv libatlas-base-dev
pip3 install torch torchvision snntorch fastapi uvicorn
```
3. Clone or copy `neuroguard/` onto the board and run systemd service:

```ini
# /etc/systemd/system/neuroguard.service
[Unit]
Description=NeuroGuard SNN Edge Surveillance Engine
After=network.target

[Service]
User=pi
WorkingDirectory=/home/pi/neuroguard/backend
ExecStart=/usr/bin/python3 -m uvicorn main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```
