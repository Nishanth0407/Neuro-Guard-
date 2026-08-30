import React from 'react';
import { Camera, Activity, Video, ShieldAlert, FileText, Settings, Eye } from 'lucide-react';

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  alertCount: number;
}

export const Sidebar: React.FC<SidebarProps> = ({ activeTab, setActiveTab, alertCount }) => {
  const navItems = [
    { id: 'live', label: 'Live Monitoring', icon: Video },
    { id: 'diagnostics', label: 'SNN Diagnostics', icon: Activity },
    { id: 'cameras', label: 'Camera Manager', icon: Camera },
    { id: 'evidence', label: 'Evidence Vault', icon: Eye },
    { id: 'alerts', label: 'Alert History', icon: ShieldAlert, badge: alertCount },
    { id: 'reports', label: 'Audit Reports', icon: FileText },
  ];

  return (
    <aside className="w-64 border-r border-cyber-border bg-[#0a0d14]/95 flex flex-col justify-between p-4 shrink-0">
      <div className="space-y-6">
        {/* Navigation Label */}
        <div className="px-3 text-[11px] font-mono font-semibold tracking-wider text-slate-500 uppercase">
          Surveillance Engine
        </div>

        {/* Menu Links */}
        <nav className="space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-gradient-to-r from-cyber-cyan/20 to-cyber-violet/20 border border-cyber-cyan/40 text-white shadow-lg shadow-cyber-cyan/5'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/60 border border-transparent'
                }`}
              >
                <div className="flex items-center gap-3">
                  <Icon className={`w-4 h-4 ${isActive ? 'text-cyber-cyan' : 'text-slate-500'}`} />
                  <span>{item.label}</span>
                </div>
                {item.badge !== undefined && item.badge > 0 && (
                  <span className="px-2 py-0.5 text-xs font-bold font-mono rounded-full bg-cyber-rose/20 text-cyber-rose border border-cyber-rose/40">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Footer Info Box */}
      <div className="p-3.5 rounded-xl glass-panel text-xs space-y-2 border border-slate-800">
        <div className="flex items-center justify-between text-slate-400 font-mono">
          <span>AI Architecture</span>
          <span className="text-cyber-cyan font-bold">PyTorch SNN</span>
        </div>
        <div className="flex items-center justify-between text-slate-400 font-mono">
          <span>Model Type</span>
          <span className="text-emerald-400 font-bold">LIF Spiking</span>
        </div>
        <div className="pt-2 border-t border-slate-800/80 flex items-center justify-between text-[11px] text-slate-500">
          <span>Deployment</span>
          <span className="text-slate-300">Edge / Cloud</span>
        </div>
      </div>
    </aside>
  );
};
