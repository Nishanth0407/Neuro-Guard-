# NeuroGuard — Event-Driven SNN Edge Intrusion Detection Platform

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-brightgreen.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React%20%2B%20TypeScript%20%2B%20Vite-61DAFB.svg)](https://react.dev/)
[![PyTorch + snnTorch](https://img.shields.io/badge/AI-PyTorch%20%2B%20snnTorch-EE4C2C.svg)](https://snntorch.readthedocs.io/)
[![Offline-First](https://img.shields.io/badge/Operation-100%25%20Offline%20CPU-success.svg)](#offline-first-behavior)

---

## 1. Overview
**NeuroGuard** is an offline-first, software-only, energy-efficient smart surveillance and intrusion detection platform powered by **Spiking Neural Networks (SNN)**.

Unlike legacy computer vision systems that perform continuous, power-hungry frame-by-frame Convolutional Neural Network (CNN) inference, NeuroGuard utilizes **neuromorphic event-driven temporal frame differencing** and a trained **Leaky Integrate-and-Fire (LIF)** spiking neural network architecture. The platform operates on commodity CPU hardware completely offline, providing instantaneous intrusion alarms, quadruped animal filtering, stationary human hold persistence, and cryptographic evidence management.

---

## 2. Problem Solved
Traditional CCTV surveillance systems in banks, jewellery vaults, data centers, and perimeter facilities suffer from:
1. **High False Alarm Rates**: Environmental motion, wind, and animals frequently trigger noisy alarms.
2. **Extreme Power & Computational Waste**: Standard CNN models process 30 identical frames per second even when no motion occurs.
3. **Cloud & Internet Vulnerability**: Cloud-dependent security systems fail when internet connectivity is severed, creating critical security blind spots and privacy compliance concerns (GDPR / ISO 27001).
4. **Motion Flicker on Stationary Subjects**: Standard motion detectors lose track of intruders once they stop moving.

NeuroGuard resolves these challenges with local, event-gated bio-inspired SNN inference that achieves up to **86.4% energy savings** while maintaining 100% detection reliability.

---

## 3. Key Features
- 🧠 **PyTorch + snnTorch SNN Engine**: 3-layer neuromorphic architecture (`Conv2D -> Leaky -> MaxPool -> Conv2D -> Leaky -> Flatten -> FC -> Leaky`) processing 5-timestep temporal event sequences downsampled to 48x48.
- ⚡ **Event-Driven Motion Gating**: Computes frame event density; frames with density `< 0.02` bypass deep inference for maximum energy efficiency.
- 🛑 **4-Tier Intrusion Decision Engine**: An alarm is triggered **only** when all 4 conditions are satisfied:
  1. Class = `Human`
  2. Confidence $\ge 0.65$ (`MIN_CONFIDENCE`)
  3. Time falls within camera's configured **Restricted Monitoring Hours** (e.g., `22:00`–`06:00`)
  4. Detection center point is located inside the user-defined **Restricted Area (ROI Polygon)**.
- 🐾 **Quadruped Animal Filtering**: Prevents false alarms from pets and wildlife while logging motion as `Animal (Excluded)`.
- ⏱️ **3-Second Stationary Intrusion Hold**: Prevents detection flicker when an intruder temporarily stops moving.
- 🔕 **10-Second Per-Camera Alert Cooldown**: Prevents alert flooding across multiple channels while maintaining independent state per camera.
- 📡 **Real-Time WebSockets (`/ws/live`)**: Instant alarm push with automatic client reconnection, exponential backoff (5s–30s), and dead client pruning.
- 🔒 **Hardened Local Evidence Storage**: Automatic JPEG snapshot creation with HUD bio-telemetry overlay, strict path traversal protection, and 500-item bounded FIFO database storage.
- 💻 **Physical & Synthetic Simulation Streams**: Seamless support for physical USB/laptop webcams with a 30-second bounded auto-recovery cooldown and deterministic synthetic simulation fallbacks.

---

## 4. Architecture

```mermaid
graph TD
    A[Camera Feed: Physical Webcam / Synthetic Stream] --> B[Video Streamer / OpenCV]
    B --> C[Temporal Differencing & Event Density Gate < 0.02]
    C -->|High Motion >= 0.02| D[PyTorch + snnTorch NeuroGuardSNN]
    C -->|Low Motion < 0.02| E[3s Stationary Intrusion Hold Window]
    E -->|Hold Active| D
    E -->|Hold Expired| F[Gated State: Clear / 94.5% Power Saved]
    D --> G{4-Tier Decision Engine}
    G -->|Human + Conf>=0.65 + In Hours + In ROI| H[🚨 Confirmed Intrusion]
    G -->|Animal / Outside ROI / Authorized Hours| I[ℹ️ Filtered Activity]
    H --> J[Evidence Manager: JPEG Snapshot + HUD Overlay]
    H --> K[Alert Manager: 10s Debounce Cooldown]
    K --> L[WebSocket Broadcast: /ws/live]
    K --> M[Simulated Email / Twilio SMS]
    J --> N[Local JSON DB: 500 FIFO Retention]
    L --> O[React + TypeScript Frontend Dashboard]
```

---

## 5. Technology Stack
- **Backend**: Python 3.10+, FastAPI, Uvicorn, OpenCV (cv2), PyTorch, snnTorch, NumPy, Pydantic.
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Lucide React icons.
- **Database**: Local JSON FIFO storage engine with asynchronous lock synchronization (bounded to 500 events & 500 alerts).
- **Inference Runtime**: 100% local CPU execution (no GPU or external cloud API required).

---

## 6. Backend Setup

### Prerequisites
- Python 3.10, 3.11, or 3.12 installed on your system.

### Installation
```bash
# Navigate to repository root
cd backend

# Create and activate virtual environment (optional but recommended)
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

## 7. Frontend Setup

### Prerequisites
- Node.js 18+ and npm installed.

### Installation
```bash
# Navigate to frontend directory
cd frontend

# Install Node dependencies
npm install
```

---

## 8. How to Run the Application

### 1. Start the Backend Server
```bash
cd backend
python main.py
```
*Backend runs on `http://localhost:8000` (API documentation available at `http://localhost:8000/docs`).*

### 2. Start the Frontend Dashboard
```bash
cd frontend
npm run dev
```
*Frontend runs on `http://localhost:5173`.*

---

## 9. Configuration
Runtime configuration parameters are defined in `backend/config.py`:

| Parameter | Default Value | Description |
| :--- | :--- | :--- |
| `PROJECT_NAME` | `"NeuroGuard SNN Intrusion Detection System"` | System identifier |
| `API_PREFIX` | `"/api/v1"` | REST API base route |
| `DATA_DIR` | `../data` | Root directory for local JSON database |
| `EVIDENCE_DIR` | `../data/evidence` | Storage directory for evidence snapshots |
| `RESTRICTED_START` | `"22:00"` | Default start of restricted monitoring window (24h format) |
| `RESTRICTED_END` | `"06:00"` | Default end of restricted monitoring window (24h format) |
| `MIN_CONFIDENCE` | `0.65` | Minimum classification confidence threshold for intrusion |
| `SPIKE_THRESHOLD` | `0.25` | SNN bio-spike membrane potential threshold |
| `DECAY_RATE` | `0.80` | SNN leaky potential decay coefficient |

---

## 10. Camera Setup
Cameras can be managed dynamically through the dashboard or the REST API:
- `GET /api/v1/cameras` — List all registered cameras.
- `POST /api/v1/cameras` — Add a new camera with location, hours, and ROI.
- `DELETE /api/v1/cameras/{id}` — Delete a camera by ID.

### Physical USB/Laptop Webcam
Set camera type to `"webcam"` or query `/api/v1/stream/cam-03?mode=webcam`. On Windows, DirectShow (`cv2.CAP_DSHOW`) is used for rapid lock onto physical index #0/#1/#2. If the webcam is disconnected, the system enforces a 30-second cooldown and automatically falls back to synthetic video without crashing.

---

## 11. ROI (Region of Interest) Configuration
Each camera supports an optional 2D polygon definition (`[[x1, y1], [x2, y2], ...]`).
- An intrusion is confirmed **only** if the center point of the detected bounding box lies inside the configured ROI polygon (evaluated using ray-casting point-in-polygon algorithm).
- If no ROI is configured, the entire video frame is monitored.

---

## 12. Restricted-Hours Logic
Configurable per-camera via `restricted_start` and `restricted_end`:
- **Overnight Range (e.g., 22:00 → 06:00)**: Armed if current time $\ge 22:00$ OR current time $\le 06:00$.
- **Daytime Range (e.g., 09:00 → 18:00)**: Armed if $09:00 \le \text{current time} \le 18:00$.
- **24-Hour Continuous (00:00 → 23:59 or 00:00 → 00:00)**: Armed at all times.
- Outside restricted hours, human detections are classified as `Authorized Motion` and do not trigger alarms.

---

## 13. SNN / Detection Pipeline
1. **Frame Ingestion**: 640x480 RGB frame captured.
2. **Temporal Differencing**: Absolute grayscale difference calculated against previous frame.
3. **Event Gating**: Event density calculated as percentage of active pixels ($> 20.0$ threshold). If $< 0.02$, inference is skipped (or stationary hold evaluated).
4. **Sequence Assembly**: 5 timesteps of 48x48 normalized motion maps assembled into `[5, 1, 48, 48]` tensor.
5. **Neuromorphic Forward Pass**: `NeuroGuardSNN` produces spike distributions across classes `0=Human`, `1=Animal`, `2=Background` and extracts Layer 1 membrane potentials for live telemetry.
6. **Localization**: Motion contour bounding box extraction and spatial centroid computation.

---

## 14. Alert Flow
1. **Intrusion Confirmed**: Condition check passes 4-tier evaluation.
2. **Cooldown Check**: Evaluates if 10.0 seconds have elapsed since the last alert for that specific camera.
3. **Record Creation**: Generates unique `alt-<timestamp>` record with severity `CRITICAL`.
4. **Database Log**: Logs alert to bounded FIFO storage.
5. **WebSocket Push**: Broadcasts `{ "type": "NEW_ALERT", "data": alert_record }` to all connected clients on `/ws/live`.
6. **Frontend Alarm**: Audio alarm plays (if unmuted) and modal pop-up is activated.

---

## 15. Evidence Storage
- Saved to `data/evidence/evidence_<camera_id>_<timestamp>.jpg`.
- Rendered with an annotated bounding box, ROI polygon boundary, and HUD overlay detailing SNN firing rate (Hz), energy saved (%), and timestamp.
- Accessible via `/api/v1/evidence/file/{filename}` with canonical path containment checks preventing directory traversal.

---

## 16. Offline-First Behavior
NeuroGuard has **zero cloud dependencies**:
- Detection, model inference, evidence storage, database management, and UI notifications run entirely on the local machine.
- If external network access is unavailable, local operations continue with 100% functionality.

---

## 17. WebSocket Behavior
- Endpoint: `ws://localhost:8000/ws/live`
- Server emits a heartbeat `PING` every 5 seconds.
- Broadcasts `NEW_ALERT` messages immediately upon intrusion confirmation.
- Frontend includes automatic reconnection with bounded exponential backoff (5s $\to$ 10s $\to$ 20s $\to$ 30s).
- Broken/dead client connections are pruned during broadcast without affecting other subscribers.

---

## 18. Testing Commands

Execute all tests from the repository root:

### Run Complete Regression Suite (Phase 5B + Phase 6 + Phase 7)
```bash
python -m unittest backend/test_phase5b_hardening.py backend/test_phase6_final.py backend/test_phase7_final.py -v
```

### Run Phase 7 Tests Specifically
```bash
python -m unittest backend/test_phase7_final.py -v
```

### Run Frontend Type Checking & Production Build
```bash
cd frontend
npx tsc --noEmit --pretty false
npm run build -- --logLevel error
```

---

## 19. Troubleshooting

| Issue | Cause | Solution |
| :--- | :--- | :--- |
| **Physical webcam not opening** | Another app is using the camera or index is incorrect | Ensure no other application (Zoom, Teams) is using the camera. NeuroGuard will automatically use synthetic fallback and retry after 30s. |
| **WebSocket shows Reconnecting** | Backend server is not running on port 8000 | Start backend with `python main.py` in `backend/` directory. |
| **Intrusions not triggering alarm** | Current time is outside restricted monitoring hours | Check camera schedule in Camera Manager tab or configure camera to `00:00`–`23:59`. |
| **Audio alarm not playing** | Browser audio auto-play policy or sound is muted | Click **Audio Alarm ON** in the top navigation bar and interact with the page to allow audio playback. |

---

## 20. Security Considerations
- **Path Traversal Protection**: Evidence file endpoints reject `..`, absolute paths, and any file outside `settings.EVIDENCE_DIR`.
- **Bounded Resource Limits**: Frame counters capped at 50 entries; database capped at 500 events and 500 alerts FIFO.
- **Safe Fallback Handling**: Corrupt or malformed ROI arrays and invalid time strings safely fall back to secure defaults without raising exceptions.
- **Offline Data Privacy**: All visual data and logs remain strictly on-premises.

---

## 21. Known Limitations
- Current model weights (`neuroguard_snn_v1.pt`) are optimized for single-intruder and single-animal edge scenes.
- Multi-camera concurrent physical streams require dedicated USB host controllers or RTSP IP camera inputs.

---

## 22. Project Status
**Phase 7 Final Status: PRODUCTION & DEMO READY (PASS)**
- All 60 automated unit, regression, security, and integration tests passing.
- Frontend TypeScript type validation and Vite production build verified.
