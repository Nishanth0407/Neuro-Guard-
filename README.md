# 🛡️ NeuroGuard

### Offline-First Edge AI Surveillance & Intrusion Detection System

NeuroGuard is an **AI-powered, offline-first surveillance system** that detects potential human intrusions using **Computer Vision and Spiking Neural Networks (SNNs)**. It processes events locally, captures evidence, triggers alarms, and provides real-time alerts through a web dashboard.

## ✨ Features

* 🧠 SNN-based intrusion detection
* 🎥 Real-time camera/webcam monitoring
* 🎯 Region of Interest (ROI) detection
* ⚡ Motion-based event filtering
* ⏰ Restricted-hours verification
* 🚨 Automatic intrusion alarm
* 📸 Evidence snapshot and video capture
* 📱 SMS and voice alert integration
* 🌐 Real-time React dashboard
* 🔄 WebSocket-based live updates
* 💾 Local event and evidence storage

## 🛠️ Tech Stack

**Backend:** Python, FastAPI, OpenCV, PyTorch, snnTorch, WebSockets

**Frontend:** React, TypeScript, Vite, Recharts, Lucide Icons

## 🏗️ Architecture

```text
Camera / Webcam
      ↓
Motion Detection
      ↓
ROI Filtering
      ↓
SNN Inference
      ↓
Intrusion Verification
      ↓
 ┌────┼────────┬─────────┐
 ↓    ↓        ↓         ↓
Alarm Evidence Alerts Dashboard
      ↓
 Local Storage
```

## 🚀 How to Run

### 1. Clone the repository

```bash
git clone https://github.com/Nishanth0407/Neuro-Guard-.git
cd Neuro-Guard-
```

### 2. Set up the backend

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Start the backend:

```powershell
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Backend runs at:

```text
http://localhost:8000
```

### 3. Set up the frontend

Open a **new terminal**:

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL displayed by Vite in your browser.

## 🧪 Testing

Run the backend test suite from the project root:

```powershell
pytest
```

## 🎯 Use Cases

NeuroGuard can be adapted for:

* 💎 Jewellery stores
* 🏦 Banks
* 🏭 Factories
* 📦 Warehouses
* 🏢 Offices
* 🔐 Restricted areas

## 🔒 Security

Store API credentials and other secrets in `.env`. **Never commit `.env` or credentials to GitHub.**

## 📌 Status

**Working Prototype — Active Development**

The core AI detection, evidence capture, alarm, alert management, dashboard, and real-time communication modules are implemented.

---

### 👨‍💻 Nishanth

**BE Computer Science Engineering — Chennai Institute of Technology**

> **Detect early. Respond instantly. Protect locally.**
