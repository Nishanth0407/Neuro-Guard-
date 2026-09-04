import React from 'react';
import { Shield, Zap, Bell, Clock, Activity, Lock, Cpu } from 'lucide-react';

interface HeaderProps {
  activeTab: string;
  activeAlarm: boolean;
  onToggleSound: () => void;
  soundEnabled: boolean;
  restrictedHoursActive: boolean;
  wsConnected?: boolean;
}

export const Header: React.FC<HeaderProps> = ({
  activeTab,
  activeAlarm,
  onToggleSound,
  soundEnabled,
  restrictedHoursActive,
  wsConnected = true,
}) => {
  return (
    <header className="h-16 border-b border-cyber-border bg-[#0a0d14]/90 backdrop-blur-md px-6 flex items-center justify-between sticky top-0 z-40">
      {/* Brand Title */}
      <div className="flex items-center gap-3">
        <div className="relative">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-cyber-cyan to-cyber-violet p-0.5 shadow-lg shadow-cyber-cyan/20">
            <div className="w-full h-full bg-[#0a0d14] rounded-[10px] flex items-center justify-center">
              <Shield className="w-5 h-5 text-cyber-cyan" />
            </div>
          </div>
          {activeAlarm && (
            <span className="absolute -top-1 -right-1 w-3.5 h-3.5 bg-cyber-rose rounded-full animate-ping" />
          )}
        </div>
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-lg font-bold tracking-wider bg-clip-text text-transparent bg-gradient-to-r from-white via-slate-100 to-slate-400">
              NEURO<span className="text-cyber-cyan">GUARD</span>
            </h1>
            <span className="px-2 py-0.5 text-[10px] font-mono font-semibold rounded bg-cyber-cyan/10 text-cyber-cyan border border-cyber-cyan/30">
              SNN v1.0
            </span>
          </div>
          <p className="text-xs text-slate-400 font-mono flex items-center gap-1.5">
            <Cpu className="w-3 h-3 text-cyber-cyan" />
            Event-Driven Bio-Spiking Engine
          </p>
        </div>
      </div>

      {/* Center Status Pill */}
      <div className="hidden md:flex items-center gap-4 bg-slate-900/60 border border-slate-800/80 rounded-full px-4 py-1.5">
        <div className="flex items-center gap-2">
          <Clock className="w-4 h-4 text-cyber-amber" />
          <span className="text-xs text-slate-300 font-mono">
            Restricted Window: <strong className="text-white">22:00 – 06:00</strong>
          </span>
        </div>

        <div className="h-3 w-px bg-slate-800" />

        <div className="flex items-center gap-2">
          <div className={`w-2.5 h-2.5 rounded-full ${restrictedHoursActive ? 'bg-cyber-emerald animate-pulse' : 'bg-amber-400'}`} />
          <span className={`text-xs font-semibold font-mono ${restrictedHoursActive ? 'text-cyber-emerald' : 'text-amber-300'}`}>
            {restrictedHoursActive ? 'ARMED (RESTRICTED HOURS)' : 'OUTSIDE RESTRICTED HOURS'}
          </span>
        </div>
      </div>

      {/* Right Controls */}
      <div className="flex items-center gap-3">
        {/* Live WebSocket Operational Status */}
        <div className="hidden lg:flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-900/80 border border-slate-800 text-[11px] font-mono">
          <span className={`w-2 h-2 rounded-full ${wsConnected ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400 animate-ping'}`} />
          <span className={wsConnected ? 'text-emerald-400 font-semibold' : 'text-amber-400 font-semibold'}>
            {wsConnected ? 'LIVE WS' : 'RECONNECTING'}
          </span>
        </div>

        {/* Sound Toggle */}
        <button
          onClick={onToggleSound}
          className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all border ${
            soundEnabled
              ? 'bg-cyber-cyan/10 text-cyber-cyan border-cyber-cyan/30 hover:bg-cyber-cyan/20'
              : 'bg-slate-800/60 text-slate-400 border-slate-700 hover:text-slate-200'
          }`}
        >
          <Bell className={`w-4 h-4 ${soundEnabled ? 'text-cyber-cyan' : 'text-slate-400'}`} />
          <span>{soundEnabled ? 'Audio Alarm ON' : 'Muted'}</span>
        </button>

        {/* Energy Savings Indicator */}
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-mono font-bold">
          <Zap className="w-4 h-4 text-emerald-400 animate-pulse" />
          <span>-86.4% Energy</span>
        </div>

        {/* User Badge */}
        <div className="flex items-center gap-2 pl-2 border-l border-slate-800">
          <div className="w-8 h-8 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center text-xs font-bold text-cyber-cyan">
            SC
          </div>
        </div>
      </div>
    </header>
  );
};
