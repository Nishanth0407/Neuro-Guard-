import React from 'react';
import { Cpu, Zap, Activity, Flame, ShieldAlert, BarChart2 } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, BarChart, Bar, Legend } from 'recharts';

export const SnnDiagnostics: React.FC = () => {
  // Mock live SNN waveform data
  const waveformData = Array.from({ length: 20 }, (_, i) => ({
    time: `${i * 5}ms`,
    membrane: 0.2 + Math.sin(i * 0.5) * 0.4 + (i % 4 === 0 ? 0.45 : 0),
    threshold: 0.8,
    spikes: i % 4 === 0 ? 1 : 0
  }));

  const energyComparisonData = [
    { metric: 'GFLOPs / Frame', CNN_ResNet: 15.4, SNN_NeuroGuard: 2.1 },
    { metric: 'Power Draw (Watts)', CNN_ResNet: 45.0, SNN_NeuroGuard: 6.5 },
    { metric: 'Latency (ms)', CNN_ResNet: 85.0, SNN_NeuroGuard: 14.2 },
    { metric: 'False Alarms / Month', CNN_ResNet: 142, SNN_NeuroGuard: 4 }
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="p-4 rounded-2xl glass-panel flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <Cpu className="w-5 h-5 text-cyber-cyan" />
            Spiking Neural Network (SNN) Diagnostic Engine
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Comparing temporal event-driven Leaky Integrate-and-Fire (LIF) processing vs frame-by-frame CNN baseline.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <div className="px-3 py-1.5 rounded-lg bg-cyber-violet/20 border border-cyber-violet/40 text-cyber-violet text-xs font-mono font-bold">
            PyTorch + snnTorch Model
          </div>
          <div className="px-3 py-1.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-mono font-bold">
            -86.4% Computational Overhead
          </div>
        </div>
      </div>

      {/* Grid: Waveform + Energy Benchmarking */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Membrane Potential Dynamics */}
        <div className="p-5 rounded-2xl glass-panel space-y-4">
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <Activity className="w-4 h-4 text-cyber-cyan" />
              LIF Membrane Potential Waveform V(t)
            </h3>
            <span className="text-xs font-mono text-cyber-amber">Threshold V_th = 0.8V</span>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={waveformData}>
                <defs>
                  <linearGradient id="colorMembrane" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#00f2fe" stopOpacity={0.5}/>
                    <stop offset="95%" stopColor="#00f2fe" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <XAxis dataKey="time" stroke="#64748b" fontSize={11} />
                <YAxis domain={[0, 1.2]} stroke="#64748b" fontSize={11} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0a0d14', borderColor: '#1e293b', borderRadius: '12px' }}
                  labelStyle={{ color: '#00f2fe', fontWeight: 'bold' }}
                />
                <Area type="monotone" dataKey="membrane" stroke="#00f2fe" strokeWidth={2} fillOpacity={1} fill="url(#colorMembrane)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800 text-xs font-mono space-y-1">
            <div className="text-slate-300 font-bold">Mathematical Formulation:</div>
            <div className="text-cyber-cyan">V[t] = β · V[t-1] + I[t]</div>
            <div className="text-slate-400">If V[t] ≥ V_th: Spike S[t]=1, Reset V[t] → 0</div>
          </div>
        </div>

        {/* CNN vs SNN Efficiency Benchmarking */}
        <div className="p-5 rounded-2xl glass-panel space-y-4">
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <Zap className="w-4 h-4 text-emerald-400" />
              SNN vs Traditional CNN Benchmark
            </h3>
            <span className="text-xs font-mono text-emerald-400">Enterprise ROI Ready</span>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={energyComparisonData} layout="vertical">
                <XAxis type="number" stroke="#64748b" fontSize={11} />
                <YAxis dataKey="metric" type="category" stroke="#94a3b8" fontSize={11} width={130} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0a0d14', borderColor: '#1e293b', borderRadius: '12px' }}
                />
                <Legend />
                <Bar dataKey="CNN_ResNet" fill="#f43f5e" name="Standard CNN (ResNet/YOLO)" radius={[0, 4, 4, 0]} />
                <Bar dataKey="SNN_NeuroGuard" fill="#10b981" name="NeuroGuard SNN (Event-Driven)" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="grid grid-cols-2 gap-3 text-xs font-mono">
            <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300">
              <span className="block text-slate-400 text-[10px]">Power Reduction</span>
              <span className="text-base font-bold">-85.5% Watts</span>
            </div>
            <div className="p-3 rounded-xl bg-cyber-cyan/10 border border-cyber-cyan/30 text-cyber-cyan">
              <span className="block text-slate-400 text-[10px]">False Alarm Reduction</span>
              <span className="text-base font-bold">97.2% Filtered</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
