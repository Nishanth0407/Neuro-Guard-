import React, { useState, useEffect } from 'react';
import { Play, Pause, AlertTriangle, ShieldCheck, Zap, Activity, Eye, Volume2, Camera, Radio, Cpu, RefreshCw } from 'lucide-react';
import { checkIsRestrictedHours } from '../utils/time';

interface LiveMonitoringProps {
  cameras: any[];
  onTriggerDetect: (camId: string, mode: string) => void;
  latestDetection: any;
}

export const LiveMonitoring: React.FC<LiveMonitoringProps> = ({
  cameras,
  onTriggerDetect,
  latestDetection,
}) => {
  const [selectedCam, setSelectedCam] = useState<string>('cam-01');
  const [simMode, setSimMode] = useState<string>('clear'); // Default to clear scene
  const [autoDetect, setAutoDetect] = useState<boolean>(false);

  // Auto trigger loop only active when user explicitly turns on play mode
  useEffect(() => {
    if (!autoDetect) return;
    const interval = setInterval(() => {
      onTriggerDetect(selectedCam, simMode);
    }, 3000);
    return () => clearInterval(interval);
  }, [selectedCam, simMode, autoDetect, onTriggerDetect]);

  const activeCamObj = cameras.find((c) => c.id === selectedCam) || cameras[0];
  const telemetry = latestDetection?.snn_telemetry || {
    event_density: 0.12,
    spike_count: 5,
    firing_rate_hz: 18.5,
    energy_saved_percent: 86.4,
    neuron_potentials: [0.4, 0.7, 0.9, 0.2, 0.6, 0.8, 0.3, 0.5]
  };

  return (
    <div className="space-y-6">
      {/* Top Banner & Control Toolbar */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 p-5 rounded-3xl glass-panel border border-slate-800/80">
        <div>
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-xl bg-cyber-cyan/10 border border-cyber-cyan/30 flex items-center justify-center text-cyber-cyan">
              <Radio className="w-4 h-4 animate-pulse" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-white tracking-wide">Live SNN Event Surveillance Stream</h2>
              <p className="text-xs text-slate-400 font-mono">
                Event-driven temporal frame processing • Zero-frame waste • Automatic quadruped animal exclusion
              </p>
            </div>
          </div>
        </div>

        {/* Stream Source Selector Toolbar */}
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs text-slate-400 font-mono mr-1">Stream Mode:</span>

          {/* Physical Laptop Webcam Button */}
          <button
            onClick={() => { setSimMode('webcam'); onTriggerDetect(selectedCam, 'webcam'); }}
            className={`px-3.5 py-2 rounded-xl text-xs font-bold font-mono flex items-center gap-2 transition-all ${
              simMode === 'webcam'
                ? 'bg-cyber-cyan text-black shadow-lg shadow-cyber-cyan/30 border border-cyber-cyan scale-[1.02]'
                : 'bg-slate-900/90 text-slate-300 hover:text-white border border-slate-800'
            }`}
          >
            <Camera className="w-4 h-4 text-cyber-cyan" />
            🎥 Live Laptop Webcam
          </button>

          {/* Human Intruder Test Button */}
          <button
            onClick={() => { setSimMode('human'); onTriggerDetect(selectedCam, 'human'); }}
            className={`px-3.5 py-2 rounded-xl text-xs font-bold font-mono flex items-center gap-2 transition-all ${
              simMode === 'human'
                ? 'bg-cyber-rose text-white shadow-lg shadow-cyber-rose/30 border border-cyber-rose scale-[1.02]'
                : 'bg-slate-900/90 text-slate-400 hover:text-white border border-slate-800'
            }`}
          >
            <AlertTriangle className="w-4 h-4 text-rose-300" />
            🚨 Human Intruder (Sim)
          </button>

          {/* Animal Exclusion Test Button */}
          <button
            onClick={() => { setSimMode('animal'); onTriggerDetect(selectedCam, 'animal'); }}
            className={`px-3.5 py-2 rounded-xl text-xs font-bold font-mono flex items-center gap-2 transition-all ${
              simMode === 'animal'
                ? 'bg-emerald-500 text-black font-extrabold shadow-lg shadow-emerald-500/30 border border-emerald-500 scale-[1.02]'
                : 'bg-slate-900/90 text-slate-400 hover:text-white border border-slate-800'
            }`}
          >
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            🛡️ Animal (Exclude)
          </button>

          {/* Clear Scene Button */}
          <button
            onClick={() => { setSimMode('clear'); onTriggerDetect(selectedCam, 'clear'); }}
            className={`px-3.5 py-2 rounded-xl text-xs font-bold font-mono transition-all ${
              simMode === 'clear'
                ? 'bg-slate-700 text-white border border-slate-600'
                : 'bg-slate-900/90 text-slate-400 hover:text-white border border-slate-800'
            }`}
          >
            Clear Scene
          </button>

          <div className="h-5 w-px bg-slate-800 mx-1" />

          {/* Auto Loop Toggle */}
          <button
            onClick={() => setAutoDetect(!autoDetect)}
            className="p-2 rounded-xl bg-slate-900 text-slate-300 hover:bg-slate-800 border border-slate-800 transition-all"
            title={autoDetect ? "Pause Auto Loop" : "Resume Auto Loop"}
          >
            {autoDetect ? <Pause className="w-4 h-4 text-amber-400" /> : <Play className="w-4 h-4 text-emerald-400" />}
          </button>
        </div>
      </div>

      {/* Main Stream Player & SNN Matrix Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Video Feed Player */}
        <div className="lg:col-span-2 space-y-4">
          <div className="relative rounded-3xl overflow-hidden glass-panel border border-slate-800/90 bg-slate-950 aspect-video group shadow-2xl">
            {/* Stream Frame Image */}
            <img
              src={`http://localhost:8000/api/v1/stream/${selectedCam}?mode=${simMode}&t=${Date.now()}`}
              alt="Live Surveillance Stream"
              className="w-full h-full object-cover"
              onError={(e: any) => {
                e.target.style.display = 'none';
              }}
            />

            {/* Scanline Overlay */}
            <div className="absolute inset-0 scanline-overlay pointer-events-none" />

            {/* Top HUD */}
            <div className="absolute top-4 left-4 right-4 flex items-center justify-between pointer-events-none">
              <div className="flex items-center gap-2 bg-slate-950/85 backdrop-blur-md px-3.5 py-1.5 rounded-xl border border-slate-800 text-xs font-mono shadow-xl">
                <div className="w-2.5 h-2.5 rounded-full bg-rose-500 animate-pulse" />
                <span className="text-white font-bold">{activeCamObj?.name || 'Main Vault'}</span>
              </div>

              {latestDetection?.is_intrusion && (
                <div className="flex items-center gap-2 bg-rose-950/90 text-white px-3.5 py-1.5 rounded-xl border border-rose-500 font-mono text-xs font-bold animate-bounce shadow-xl">
                  <AlertTriangle className="w-4 h-4 text-amber-300" />
                  <span>ALARM: HUMAN INTRUSION</span>
                </div>
              )}

              {latestDetection?.label === 'Human' && !latestDetection?.is_intrusion && (
                <div className="flex items-center gap-2 bg-cyan-950/90 text-cyan-300 px-3.5 py-1.5 rounded-xl border border-cyber-cyan/50 font-mono text-xs font-bold shadow-xl">
                  <ShieldCheck className="w-4 h-4 text-cyber-cyan" />
                  <span>AUTHORIZED HUMAN MOTION</span>
                </div>
              )}

              {latestDetection?.label === 'Animal' && (
                <div className="flex items-center gap-2 bg-emerald-950/90 text-emerald-300 px-3.5 py-1.5 rounded-xl border border-emerald-500 font-mono text-xs font-bold shadow-xl">
                  <ShieldCheck className="w-4 h-4 text-emerald-400" />
                  <span>ANIMAL MOTION FILTERED</span>
                </div>
              )}
            </div>

            {/* Bottom HUD: Live SNN Firing Meter */}
            <div className="absolute bottom-4 left-4 right-4 bg-slate-950/90 backdrop-blur-md p-3.5 rounded-2xl border border-slate-800/90 flex items-center justify-between text-xs font-mono">
              <div className="flex items-center gap-5">
                <div>
                  <span className="text-slate-400 block text-[10px] uppercase">Spike Rate</span>
                  <span className="text-cyber-cyan font-bold text-sm">{telemetry.firing_rate_hz} Hz</span>
                </div>
                <div className="h-6 w-px bg-slate-800" />
                <div>
                  <span className="text-slate-400 block text-[10px] uppercase">Event Density</span>
                  <span className="text-white font-bold text-sm">{(telemetry.event_density * 100).toFixed(1)}%</span>
                </div>
              </div>

              <div className="flex items-center gap-2 bg-emerald-500/10 border border-emerald-500/30 px-3 py-1.5 rounded-xl text-emerald-400 font-bold">
                <Zap className="w-4 h-4 text-emerald-400" />
                <span>{telemetry.energy_saved_percent}% Energy Saved</span>
              </div>
            </div>
          </div>

          {/* Camera Selection Thumbnails */}
          <div className="grid grid-cols-3 gap-3">
            {cameras.map((cam) => {
              const isSelected = cam.id === selectedCam;
              return (
                <button
                  key={cam.id}
                  onClick={() => { setSelectedCam(cam.id); onTriggerDetect(cam.id, simMode); }}
                  className={`p-3.5 rounded-2xl text-left transition-all ${
                    isSelected
                      ? 'glass-panel-glow border-cyber-cyan scale-[1.01]'
                      : 'glass-panel hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-bold text-white truncate">{cam.name}</span>
                    <span className={`w-2.5 h-2.5 rounded-full ${isSelected ? 'bg-cyber-cyan animate-pulse' : 'bg-slate-600'}`} />
                  </div>
                  <div className="text-[11px] text-slate-400 font-mono truncate">{cam.location}</div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Right Column: SNN Bio-Spike Array & Live Telemetry */}
        <div className="space-y-4">
          {/* Spiking Neuron Activity Box */}
          <div className="p-5 rounded-3xl glass-panel space-y-4 border border-slate-800">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center gap-2">
                <Activity className="w-4 h-4 text-cyber-cyan" />
                <h3 className="text-sm font-bold text-white">SNN Temporal Spike Matrix</h3>
              </div>
              <span className="text-[10px] font-mono text-slate-400">8-Neuron LIF</span>
            </div>

            {/* Membrane Potentials Bar Array */}
            <div className="space-y-3">
              {(telemetry.neuron_potentials || [0.4, 0.7, 0.9, 0.2, 0.6, 0.8, 0.3, 0.5]).map((v: number, idx: number) => {
                const isFired = v >= 0.8;
                return (
                  <div key={idx} className="space-y-1">
                    <div className="flex justify-between text-[11px] font-mono">
                      <span className="text-slate-400">Neuron #{idx + 1}</span>
                      <span className={isFired ? 'text-amber-400 font-bold animate-pulse' : 'text-cyber-cyan'}>
                        {isFired ? '⚡ SPIKE FIRED' : `${(v * 100).toFixed(0)}% Vm`}
                      </span>
                    </div>
                    <div className="h-2 rounded-full bg-slate-950 overflow-hidden border border-slate-800">
                      <div
                        className={`h-full transition-all duration-300 ${
                          isFired
                            ? 'bg-gradient-to-r from-amber-400 to-rose-500 shadow-md shadow-rose-500/50'
                            : 'bg-gradient-to-r from-cyber-cyan to-cyber-violet'
                        }`}
                        style={{ width: `${Math.min(100, v * 100)}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Quick Security Metrics Card */}
          <div className="p-5 rounded-3xl glass-panel space-y-3 border border-slate-800">
            <h4 className="text-xs font-mono font-bold text-slate-400 uppercase tracking-wider">
              Intrusion Rule Compliance
            </h4>

            {(() => {
              const isCamRestricted = checkIsRestrictedHours(
                activeCamObj?.restricted_start || '22:00',
                activeCamObj?.restricted_end || '06:00'
              );
              const camStart = activeCamObj?.restricted_start || '22:00';
              const camEnd = activeCamObj?.restricted_end || '06:00';

              return (
                <div className="space-y-2 font-mono text-xs">
                  <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950/70 border border-slate-800/80">
                    <span className="text-slate-300">Restricted Window</span>
                    <span className={`font-bold ${isCamRestricted ? 'text-emerald-400' : 'text-amber-400'}`}>
                      {camStart} – {camEnd} ({isCamRestricted ? 'ARMED' : 'OUTSIDE RESTRICTED HOURS'})
                    </span>
                  </div>
                  <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950/70 border border-slate-800/80">
                    <span className="text-slate-300">Animal Exclusion</span>
                    <span className="text-cyber-cyan font-bold">ACTIVE (SNN Aspect)</span>
                  </div>
                  <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950/70 border border-slate-800/80">
                    <span className="text-slate-300">Latency / Event</span>
                    <span className="text-amber-400 font-bold">14.2 ms</span>
                  </div>
                </div>
              );
            })()}
          </div>
        </div>
      </div>
    </div>
  );
};
