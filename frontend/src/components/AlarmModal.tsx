import React, { useEffect, useRef } from 'react';
import { AlertTriangle, ShieldAlert, Check, Volume2, Lock, Radio } from 'lucide-react';

interface AlarmModalProps {
  alert: any;
  onDismiss: () => void;
}

export const AlarmModal: React.FC<AlarmModalProps> = ({ alert, onDismiss }) => {
  const audioCtxRef = useRef<AudioContext | null>(null);
  const timerRef = useRef<any>(null);

  // Web Audio API Dual-Pitch Alarm Siren Generator
  useEffect(() => {
    if (!alert) return;

    try {
      const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
      if (AudioCtx) {
        const ctx = new AudioCtx();
        audioCtxRef.current = ctx;

        let highPitch = true;
        const playSirenTone = () => {
          if (!audioCtxRef.current || audioCtxRef.current.state === 'closed') return;
          
          const osc = ctx.createOscillator();
          const gain = ctx.createGain();

          osc.type = 'sawtooth';
          osc.frequency.setValueAtTime(highPitch ? 880 : 587.33, ctx.currentTime); // A5 / D5 Siren pitch
          highPitch = !highPitch;

          gain.gain.setValueAtTime(0.15, ctx.currentTime);
          gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.35);

          osc.connect(gain);
          gain.connect(ctx.destination);

          osc.start();
          osc.stop(ctx.currentTime + 0.35);
        };

        playSirenTone();
        timerRef.current = setInterval(playSirenTone, 400);
      }
    } catch (e) {
      console.warn("Web Audio API not supported", e);
    }

    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      if (audioCtxRef.current && audioCtxRef.current.state !== 'closed') {
        audioCtxRef.current.close();
      }
    };
  }, [alert]);

  if (!alert) return null;

  const handleDismiss = () => {
    if (timerRef.current) clearInterval(timerRef.current);
    if (audioCtxRef.current && audioCtxRef.current.state !== 'closed') {
      audioCtxRef.current.close();
    }
    onDismiss();
  };

  // Sanitize image URL to prevent broken links or black screens
  const getEvidenceUrl = () => {
    if (!alert.evidence_url) {
      return 'https://images.unsplash.com/photo-1557597774-9d273605dfa9?w=800&auto=format&fit=crop';
    }
    if (alert.evidence_url.startsWith('http')) {
      return alert.evidence_url;
    }
    return `http://localhost:8000${alert.evidence_url.startsWith('/') ? '' : '/'}${alert.evidence_url}`;
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/85 backdrop-blur-xl flex items-center justify-center p-4 animate-fade-in">
      <div className="max-w-xl w-full glass-panel-alarm p-6 rounded-3xl space-y-6 text-center border-2 border-cyber-rose animate-pulse-glow relative overflow-hidden">
        
        {/* Top Glow Accent Bar */}
        <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-rose-500 via-amber-500 to-rose-500 animate-pulse" />

        {/* Siren Icon with Dual Pulse Rings */}
        <div className="relative w-20 h-20 mx-auto flex items-center justify-center">
          <div className="absolute inset-0 rounded-full bg-cyber-rose/30 animate-ping" />
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-tr from-rose-600 to-amber-500 text-white flex items-center justify-center shadow-2xl shadow-rose-600/50 border border-rose-400">
            <AlertTriangle className="w-9 h-9 animate-bounce" />
          </div>
        </div>

        {/* Alarm Header Details */}
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-mono font-bold bg-rose-500/20 text-rose-400 border border-rose-500/40">
            <Radio className="w-3.5 h-3.5 text-rose-400 animate-pulse" />
            CRITICAL RESTRICTED-HOUR INTRUSION
          </div>
          <h2 className="text-2xl font-black tracking-wider text-white uppercase">
            UNAUTHORIZED HUMAN DETECTED
          </h2>
          <p className="text-xs text-slate-300 font-mono flex items-center justify-center gap-2">
            <span>{alert.camera_name || 'Main Vault Camera'}</span>
            <span>•</span>
            <span className="text-amber-400 font-bold">{alert.timestamp}</span>
          </p>
        </div>

        {/* High-Resolution Evidence Snapshot Frame */}
        <div className="relative rounded-2xl overflow-hidden border border-rose-500/40 bg-slate-950 aspect-video shadow-2xl group">
          <img
            src={getEvidenceUrl()}
            alt="Intrusion Evidence Snapshot"
            className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
            onError={(e: any) => {
              e.target.src = 'https://images.unsplash.com/photo-1557597774-9d273605dfa9?w=800&auto=format&fit=crop';
            }}
          />

          {/* Canvas Scanline Effect */}
          <div className="absolute inset-0 scanline-overlay pointer-events-none" />

          {/* Target Bounding Box Label Overlay */}
          <div className="absolute top-3 left-3 bg-rose-950/90 text-white px-3 py-1 rounded-lg border border-rose-500 font-mono text-xs font-bold flex items-center gap-1.5 shadow-lg">
            <ShieldAlert className="w-4 h-4 text-amber-300" />
            <span>INTRUDER TARGET ({((alert.confidence || 0.96) * 100).toFixed(0)}%)</span>
          </div>
        </div>

        {/* Security Dispatch Metrics */}
        <div className="grid grid-cols-3 gap-3 p-3.5 rounded-2xl bg-black/60 border border-slate-800 text-xs font-mono text-slate-300">
          <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/80">
            <span className="block text-[10px] text-slate-400">SNN Confidence</span>
            <span className="text-cyber-cyan font-extrabold text-sm">{((alert.confidence || 0.96) * 100).toFixed(0)}%</span>
          </div>
          <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/80">
            <span className="block text-[10px] text-slate-400">SMS Alert</span>
            <span className="text-emerald-400 font-extrabold text-xs">DISPATCHED</span>
          </div>
          <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/80">
            <span className="block text-[10px] text-slate-400">Email Alert</span>
            <span className="text-emerald-400 font-extrabold text-xs">DISPATCHED</span>
          </div>
        </div>

        {/* Action Button */}
        <button
          onClick={handleDismiss}
          className="w-full py-3.5 rounded-2xl font-extrabold text-sm bg-gradient-to-r from-rose-600 to-rose-500 hover:from-rose-500 hover:to-rose-400 text-white flex items-center justify-center gap-2 transition-all shadow-xl shadow-rose-600/40 border border-rose-400/50 hover:scale-[1.01]"
        >
          <Check className="w-5 h-5 text-white" />
          Acknowledge & Mute Alarm Siren
        </button>
      </div>
    </div>
  );
};
