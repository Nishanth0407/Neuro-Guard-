# NeuroGuard — Autonomous AI Security Agent

NeuroGuard is not just a surveillance system — it's an AI security guard that **thinks, decides, and acts**.

Traditional CCTV systems in jewellery shops, banks, warehouses, and factories record continuously but still need a human watching 24/7. That means high manpower cost, frequent false alarms, and real risk of theft slipping through. Most systems also depend on cloud storage — so if the internet goes down, notifications fail, uploads fail, and privacy is a concern since footage sits on someone else's servers.

NeuroGuard solves this with a local-first, autonomous AI agent that runs on-site.

## How it works

1. **Capture** — Live video is captured from CCTV cameras using OpenCV.
2. **Detect** — On motion, an Event-Driven Spiking Neural Network (SNN) classifies the movement as normal or a suspicious human intrusion.
3. **Reason** — An AI agent evaluates context: Is it a restricted time? A restricted area? What's the threat level? It builds an action plan from this.
4. **Act** — On a confirmed intrusion, NeuroGuard:
   - Captures a screenshot
   - Records a 10-second evidence video
   - Logs event details to a local SQLite database
   - Triggers an alarm and updates the live dashboard
5. **Communicate**
   - If internet is available → sends an email alert
   - If internet is down → sends an SMS via a GSM SIM module
   - If both are unavailable → the alert is queued in an **offline alert queue** (never dropped) and auto-retried once connectivity returns

## Why it's different

- No cloud storage dependency → better privacy, works fully offline
- Reduces manual 24/7 monitoring and false alarms
- Evidence is never lost, even during communication failures
- Runs as an autonomous agent, not just a passive recorder

## Target users

Jewellery shops, banks, warehouses, factories, retail stores, hospitals, educational institutions, and other high-value asset protection environments.

## Project structure

```
neuroguard/
├── backend/          # FastAPI backend, SNN engine, alerting, evidence handling
│   ├── main.py
│   ├── snn_engine.py
│   ├── alerts.py
│   ├── database.py
│   ├── evidence.py
│   ├── video_streamer.py
│   ├── config.py
│   └── requirements.txt
├── frontend/         # React + Vite + TypeScript dashboard
│   └── src/
├── data/             # Local storage (SQLite/JSON + evidence media, gitignored)
├── INTEGRATION_GUIDE.md
└── VSCODE_RUN_GUIDE.md
```

## Getting started

See `VSCODE_RUN_GUIDE.md` and `INTEGRATION_GUIDE.md` for setup and run instructions.

**Backend**
```bash
cd backend
pip install -r requirements.txt
python main.py
```

**Frontend**
```bash
cd frontend
npm install
npm run dev
```

## Note on configuration

`backend/config.py` currently contains placeholder values for email/Twilio credentials. Replace these with your own credentials (ideally via environment variables / a `.env` file, which is already gitignored) before deploying.
