# 💻 NeuroGuard: Step-by-Step VS Code Execution & "Pakka" Output Guide

Follow these exact steps to run **NeuroGuard** inside **Visual Studio Code (VS Code)** and verify 100% working live outputs.

---

## 📌 Step 1: Open Project Folder in VS Code

1. Open **Visual Studio Code**.
2. Click **File** ➔ **Open Folder...** (or press `Ctrl + K`, `Ctrl + O`).
3. Select the project path:
   `C:\Users\ANURADHA\Downloads\openremote-master\neuroguard`
4. Click **Select Folder**.

---

## 📌 Step 2: Open Dual Integrated Terminals in VS Code

In VS Code, press `Ctrl + ~` (or go to top menu **Terminal** ➔ **New Terminal**).

You need **2 terminals** side-by-side:

1. In the terminal pane, click the **`+`** icon (or down arrow next to `+`) to create a second terminal tab.
2. Rename/identify them as:
   - **Terminal 1**: Backend (FastAPI + PyTorch SNN)
   - **Terminal 2**: Frontend (React + Vite + Tailwind)

---

## 📌 Step 3: Run Backend Service (Terminal 1)

In **Terminal 1**, run these commands:

```cmd
cd backend
py -3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### ✅ Pakka Output Check for Terminal 1:
You should see:
```text
INFO:     Started server process [PID]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

---

## 📌 Step 4: Run Frontend Dashboard (Terminal 2)

In **Terminal 2**, run these commands:

```cmd
cd frontend
npm run dev
```

### ✅ Pakka Output Check for Terminal 2:
You should see:
```text
  VITE v5.4.21  ready in 450 ms

  ➜  Local:   http://localhost:5173/
  ➜  Network: use --host to expose
  ➜  press h + enter to show help
```

---

## 📌 Step 5: Test & Verify Live Outputs in Browser

Hold `Ctrl` and click `http://localhost:5173/` in the VS Code terminal (or open Google Chrome and navigate to `http://localhost:5173`).

### 🎯 Step-by-Step Live Feature Verification:

1. **Live Monitoring Tab**:
   - Click the **🚨 Human Intruder** button:
     - 🔴 **Visual Alert**: Red bounding box appears on screen (`TARGET: RESTRICTED HUMAN INTRUDER`).
     - 🔊 **Audio Alarm**: High-priority intrusion alarm siren triggers.
     - 📱 **Dispatch Logs**: Simulated Twilio SMS and Gmail alerts dispatched.
     - 💾 **Auto-Snapshot**: Instant evidence photo saved with timestamp into `data/evidence/`.
   - Click the **🛡️ Animal (Exclude)** button:
     - 🟢 **Animal Exclusion**: Green bounding box (`TARGET: EXCLUDED ANIMAL MOTION`).
     - 🚫 **Zero False Alarms**: Siren stays quiet, zero false alarms triggered.

2. **SNN Diagnostics Tab**:
   - Inspect the **LIF Membrane Waveform Chart** ($V[t] = \beta \cdot V[t-1] + I[t]$).
   - Verify the **SNN vs CNN Energy Savings Graph**: **86.4% reduction** in power draw.

3. **Evidence Vault Tab**:
   - View captured high-resolution snapshot gallery with confidence scores, timestamps, and camera IDs.

4. **Audit Reports Tab**:
   - View ISO-27001, GDPR privacy, and ESG energy metrics.
   - Click **Export Audit PDF Report** for compliance audit printouts.
