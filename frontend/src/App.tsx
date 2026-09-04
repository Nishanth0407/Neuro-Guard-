import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Header } from './components/Header';
import { Sidebar } from './components/Sidebar';
import { LiveMonitoring } from './components/LiveMonitoring';
import { SnnDiagnostics } from './components/SnnDiagnostics';
import { CameraManager } from './components/CameraManager';
import { EvidenceVault } from './components/EvidenceVault';
import { AnalyticsReports } from './components/AnalyticsReports';
import { AlarmModal } from './components/AlarmModal';
import { AlertTriangle, ShieldCheck } from 'lucide-react';
import { checkIsRestrictedHours } from './utils/time';
import { soundEngine } from './utils/audio';

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<string>('live');
  const [cameras, setCameras] = useState<any[]>([
    { id: 'cam-01', name: 'Main Entrance Vault', type: 'simulated', location: 'Building A - Ground Floor', status: 'Active', restricted_start: '22:00', restricted_end: '06:00' },
    { id: 'cam-02', name: 'Perimeter Gate North', type: 'simulated', location: 'Outdoor Perimeter', status: 'Active', restricted_start: '20:00', restricted_end: '07:00' },
    { id: 'cam-03', name: 'Server Room Corridor', type: 'webcam', location: 'Building B - Floor 2', status: 'Active', restricted_start: '00:00', restricted_end: '23:59' }
  ]);
  const [events, setEvents] = useState<any[]>([]);
  const [alerts, setAlerts] = useState<any[]>([]);
  const [latestDetection, setLatestDetection] = useState<any>(null);
  const [activeAlarmModal, setActiveAlarmModal] = useState<any>(null);
  const [soundEnabled, setSoundEnabled] = useState<boolean>(true);
  const [wsConnected, setWsConnected] = useState<boolean>(false);
  const [restrictedHoursActive, setRestrictedHoursActive] = useState<boolean>(() => checkIsRestrictedHours());

  // Global user interaction listener to unlock browser Web Audio API
  useEffect(() => {
    const handleGesture = () => {
      soundEngine.unlockAudio();
    };
    window.addEventListener('pointerdown', handleGesture, { once: true });
    window.addEventListener('keydown', handleGesture, { once: true });
    return () => {
      window.removeEventListener('pointerdown', handleGesture);
      window.removeEventListener('keydown', handleGesture);
    };
  }, []);

  // Periodically refresh restricted hours active status
  useEffect(() => {
    const timer = setInterval(() => {
      setRestrictedHoursActive(checkIsRestrictedHours());
    }, 15000);
    return () => clearInterval(timer);
  }, []);

  // Ref-backed soundEnabled to avoid tearing down WebSocket on sound toggle
  const soundEnabledRef = useRef<boolean>(soundEnabled);
  useEffect(() => {
    soundEnabledRef.current = soundEnabled;
  }, [soundEnabled]);

  const handleToggleSound = () => {
    setSoundEnabled((prev) => {
      const next = !prev;
      if (next) {
        soundEngine.unlockAudio();
        soundEngine.playTestBeep();
      } else {
        soundEngine.stopSiren();
      }
      return next;
    });
  };

  // Helper to validate whether an incoming alert is structurally valid
  const isValidAlert = useCallback((alt: any): boolean => {
    return Boolean(
      alt &&
      typeof alt === 'object' &&
      typeof alt.id === 'string' &&
      alt.id.trim().length > 0 &&
      (alt.camera_name || alt.camera_id) &&
      alt.timestamp &&
      (alt.message || alt.type || alt.severity)
    );
  }, []);

  // Duplicate Alert Protection helper
  const addAlertIfNew = useCallback((newAlert: any) => {
    if (!newAlert || !isValidAlert(newAlert)) return;

    setAlerts((prev) => {
      // Check if alert with same ID already exists
      if (newAlert.id && prev.some((a) => a.id === newAlert.id)) {
        return prev;
      }
      return [newAlert, ...prev];
    });

    if (newAlert.severity === 'CRITICAL') {
      console.log(`[NEUROGUARD AUDIO] NEW_ALERT received (id: ${newAlert.id}, camera: ${newAlert.camera_name || newAlert.camera_id})`);
      setActiveAlarmModal((current: any) => {
        if (current && newAlert.id && current.id === newAlert.id) {
          return current;
        }
        return newAlert;
      });

      if (soundEnabledRef.current) {
        console.log('[NEUROGUARD AUDIO] Alarm trigger requested (Audio Alarm ON)');
        soundEngine.startSiren();
      } else {
        console.log('[NEUROGUARD AUDIO] Alarm trigger suppressed (Audio Alarm Muted)');
      }
    }
  }, [isValidAlert]);

  // Fetch initial data from backend
  const fetchData = async () => {
    try {
      const camRes = await fetch('http://localhost:8000/api/v1/cameras');
      if (camRes.ok) {
        const data = await camRes.json();
        if (data.cameras && data.cameras.length > 0) {
          setCameras(data.cameras);
        }
      }

      const evtRes = await fetch('http://localhost:8000/api/v1/events');
      if (evtRes.ok) {
        const data = await evtRes.json();
        setEvents(data.events || []);
      }

      const altRes = await fetch('http://localhost:8000/api/v1/alerts');
      if (altRes.ok) {
        const data = await altRes.json();
        if (data.alerts && Array.isArray(data.alerts)) {
          // Safely filter out malformed historical records
          const validIncoming = data.alerts.filter(isValidAlert);
          setAlerts((prev) => {
            const existingIds = new Set(prev.map((a: any) => a.id).filter(Boolean));
            const newIncoming = validIncoming.filter((a: any) => !existingIds.has(a.id));
            if (newIncoming.length === 0) return prev;
            return [...newIncoming, ...prev];
          });
        }
      }
    } catch (err) {
      console.warn("Backend API connecting...", err);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 4000);
    return () => clearInterval(interval);
  }, []);

  // WebSockets for Real-time Alarm push with automatic reconnect and stable lifecycle
  useEffect(() => {
    let ws: WebSocket | null = null;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    let reconnectDelay = 5000;
    let isMounted = true;

    const connectWebSocket = () => {
      if (!isMounted) return;

      if (reconnectTimer) {
        clearTimeout(reconnectTimer);
        reconnectTimer = null;
      }

      try {
        ws = new WebSocket('ws://localhost:8000/ws/live');

        ws.onopen = () => {
          console.log('[NEUROGUARD WS] Connected');
          setWsConnected(true);
          reconnectDelay = 5000;
          if (reconnectTimer) {
            clearTimeout(reconnectTimer);
            reconnectTimer = null;
          }
        };

        ws.onmessage = (evt) => {
          try {
            const msg = JSON.parse(evt.data);

            if (msg.type === 'NEW_ALERT' && msg.data) {
              addAlertIfNew(msg.data);
            }
          } catch (e) {
            console.warn('[NEUROGUARD WS] Invalid message received');
          }
        };

        ws.onerror = () => {
          console.warn('[NEUROGUARD WS] Connection error');
          setWsConnected(false);
        };

        ws.onclose = () => {
          setWsConnected(false);
          if (!isMounted) return;
          console.warn(
            `[NEUROGUARD WS] Disconnected. Reconnecting in ${reconnectDelay / 1000}s...`
          );

          if (reconnectTimer) {
            clearTimeout(reconnectTimer);
          }

          reconnectTimer = setTimeout(() => {
            if (!isMounted) return;
            connectWebSocket();

            // Bounded exponential backoff:
            // 5s -> 10s -> 20s -> 30s -> 30s... (max 30s)
            reconnectDelay = Math.min(reconnectDelay * 2, 30000);
          }, reconnectDelay);
        };
      } catch (e) {
        setWsConnected(false);
        console.warn('[NEUROGUARD WS] Failed to create connection');

        if (isMounted) {
          if (reconnectTimer) {
            clearTimeout(reconnectTimer);
          }
          reconnectTimer = setTimeout(() => {
            if (!isMounted) return;
            connectWebSocket();
            reconnectDelay = Math.min(reconnectDelay * 2, 30000);
          }, reconnectDelay);
        }
      }
    };

    connectWebSocket();

    return () => {
      isMounted = false;

      if (reconnectTimer) {
        clearTimeout(reconnectTimer);
        reconnectTimer = null;
      }

      if (ws) {
        ws.onclose = null;
        ws.onerror = null;
        ws.onmessage = null;
        ws.onopen = null;
        ws.close();
        ws = null;
      }
    };
  }, [addAlertIfNew]);

  const handleTriggerDetect = async (camId: string, mode: string) => {
    try {
      const res = await fetch(`http://localhost:8000/api/v1/detect/${camId}?sim_mode=${mode}`);
      if (res.ok) {
        const data = await res.json();
        setLatestDetection(data);
        if (data.evidence) {
          setEvents((prev) => [data.evidence, ...prev]);
        }
        if (data.alert) {
          addAlertIfNew(data.alert);
        }
      }
    } catch (err) {
      console.error("Detect error:", err);
    }
  };

  const handleAddCamera = async (newCam: any) => {
    try {
      const res = await fetch('http://localhost:8000/api/v1/cameras', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(newCam)
      });
      if (res.ok) {
        fetchData();
      }
    } catch (err) {
      setCameras((prev) => [...prev, { ...newCam, id: `cam-0${prev.length + 1}`, status: 'Active' }]);
    }
  };

  const handleDeleteCamera = async (camId: string) => {
    try {
      await fetch(`http://localhost:8000/api/v1/cameras/${camId}`, { method: 'DELETE' });
      fetchData();
    } catch (err) {
      setCameras((prev) => prev.filter((c) => c.id !== camId));
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#080b11] text-slate-100 selection:bg-cyber-cyan selection:text-black">
      {/* Top Navbar */}
      <Header
        activeTab={activeTab}
        activeAlarm={Boolean(activeAlarmModal)}
        onToggleSound={handleToggleSound}
        soundEnabled={soundEnabled}
        restrictedHoursActive={restrictedHoursActive}
        wsConnected={wsConnected}
      />

      {/* Main Layout */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Navigation Sidebar */}
        <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} alertCount={alerts.length} />

        {/* Content Body Area */}
        <main className="flex-1 overflow-y-auto p-6 space-y-6">
          {activeTab === 'live' && (
            <LiveMonitoring
              cameras={cameras}
              onTriggerDetect={handleTriggerDetect}
              latestDetection={latestDetection}
            />
          )}

          {activeTab === 'diagnostics' && <SnnDiagnostics />}

          {activeTab === 'cameras' && (
            <CameraManager
              cameras={cameras}
              onAddCamera={handleAddCamera}
              onDeleteCamera={handleDeleteCamera}
            />
          )}

          {activeTab === 'evidence' && <EvidenceVault events={events} />}

          {activeTab === 'alerts' && (
            <div className="space-y-4">
              <div className="p-4 rounded-2xl glass-panel flex justify-between items-center">
                <h2 className="text-lg font-bold text-white flex items-center gap-2">
                  <AlertTriangle className="w-5 h-5 text-cyber-rose" />
                  Alert Notification History Log ({alerts.length})
                </h2>
              </div>
              <div className="space-y-3">
                {alerts.length === 0 ? (
                  <div className="p-8 text-center text-slate-500 font-mono text-xs glass-panel rounded-2xl border border-slate-800/80">
                    No intrusion alerts recorded. System perimeter secure.
                  </div>
                ) : (
                  alerts.map((alt) => (
                    <div key={alt.id} className="p-4 rounded-xl glass-panel flex items-center justify-between font-mono text-xs border border-slate-800">
                      <div className="flex items-center gap-3">
                        <div className={`p-2 rounded-lg ${alt.severity === 'CRITICAL' ? 'bg-cyber-rose/20 text-cyber-rose' : 'bg-emerald-500/20 text-emerald-400'}`}>
                          {alt.severity === 'CRITICAL' ? <AlertTriangle className="w-5 h-5" /> : <ShieldCheck className="w-5 h-5" />}
                        </div>
                        <div>
                          <div className="font-bold text-white text-sm">{alt.message || alt.type || `Alert (${alt.id})`}</div>
                          <div className="text-slate-400 mt-1">{alt.camera_name || alt.camera_id || 'System'} • {alt.timestamp || 'N/A'}</div>
                        </div>
                      </div>
                      <div className="text-right">
                        <span className="px-2.5 py-1 rounded bg-slate-800 text-cyber-cyan font-bold">
                          {alt.channels_sent?.sms ? 'SMS+EMAIL DISPATCHED' : 'BROWSER DISPATCHED'}
                        </span>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          {activeTab === 'reports' && <AnalyticsReports />}
        </main>
      </div>

      {/* Critical Alarm Modal Popup */}
      <AlarmModal
        alert={activeAlarmModal}
        onDismiss={() => {
          soundEngine.stopSiren();
          setActiveAlarmModal(null);
        }}
      />
    </div>
  );
};

export default App;
