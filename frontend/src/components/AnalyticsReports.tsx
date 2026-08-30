import React from 'react';
import { FileText, Download, CheckCircle, Shield, Award, Zap, AlertTriangle, TrendingUp } from 'lucide-react';

export const AnalyticsReports: React.FC = () => {
  const handleDownloadPDF = () => {
    window.print();
  };

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="p-5 rounded-2xl glass-panel flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <FileText className="w-5 h-5 text-cyber-cyan" />
            Security Compliance & Audit Reports
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Certified compliance telemetry, energy conservation audit summaries, and intrusion logs for financial/enterprise vaults.
          </p>
        </div>

        <button
          onClick={handleDownloadPDF}
          className="px-4 py-2.5 rounded-xl font-bold bg-gradient-to-r from-cyber-cyan to-cyber-violet text-black flex items-center gap-2 hover:opacity-90 transition-all shadow-lg shadow-cyber-cyan/20"
        >
          <Download className="w-4 h-4" />
          Export Audit PDF Report
        </button>
      </div>

      {/* Compliance Standard Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="p-5 rounded-2xl glass-panel space-y-3 border border-slate-800">
          <div className="flex items-center justify-between">
            <Shield className="w-6 h-6 text-cyber-cyan" />
            <span className="px-2.5 py-0.5 rounded-full text-[10px] font-mono font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
              PASSED AUDIT
            </span>
          </div>
          <h3 className="text-sm font-bold text-white">ISO-27001 Security Standard</h3>
          <p className="text-xs text-slate-400">
            Perimeter intrusion logging, restricted-hours access rules, and automated evidence preservation.
          </p>
        </div>

        <div className="p-5 rounded-2xl glass-panel space-y-3 border border-slate-800">
          <div className="flex items-center justify-between">
            <Award className="w-6 h-6 text-cyber-violet" />
            <span className="px-2.5 py-0.5 rounded-full text-[10px] font-mono font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
              COMPLIANT
            </span>
          </div>
          <h3 className="text-sm font-bold text-white">GDPR Privacy & Edge Storage</h3>
          <p className="text-xs text-slate-400">
            Event-driven spike processing preserves privacy by analyzing low-level luminance temporal spikes without continuous biometric harvesting.
          </p>
        </div>

        <div className="p-5 rounded-2xl glass-panel space-y-3 border border-slate-800">
          <div className="flex items-center justify-between">
            <Zap className="w-6 h-6 text-emerald-400" />
            <span className="px-2.5 py-0.5 rounded-full text-[10px] font-mono font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
              GREEN AI CERTIFIED
            </span>
          </div>
          <h3 className="text-sm font-bold text-white">ESG Power Consumption</h3>
          <p className="text-xs text-slate-400">
            Reduces carbon footprint and power draw by 86.4% compared to legacy 24/7 CNN video inference models.
          </p>
        </div>
      </div>

      {/* Audit Summary Printable Box */}
      <div className="p-6 rounded-2xl glass-panel space-y-6 border border-slate-800 font-mono">
        <div className="flex items-center justify-between border-b border-slate-800 pb-4">
          <div>
            <h3 className="text-base font-bold text-white">NEUROGUARD MONTHLY SURVEILLANCE REPORT</h3>
            <span className="text-xs text-slate-400">Period: August 2026 | Site: Main Commercial Vault & Warehouse</span>
          </div>
          <div className="text-right text-xs text-cyber-cyan font-bold">
            Doc Ref: NG-AUDIT-2026-0803
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
          <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800">
            <span className="text-slate-400 block text-[10px]">Total Hours Armed</span>
            <span className="text-lg font-bold text-white">720.0 hrs</span>
          </div>
          <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800">
            <span className="text-slate-400 block text-[10px]">Intrusions Blocked</span>
            <span className="text-lg font-bold text-cyber-rose">18 Detected</span>
          </div>
          <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800">
            <span className="text-slate-400 block text-[10px]">False Alarms Excluded</span>
            <span className="text-lg font-bold text-emerald-400">142 Animals</span>
          </div>
          <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800">
            <span className="text-slate-400 block text-[10px]">Energy Conserved</span>
            <span className="text-lg font-bold text-cyber-cyan">412.5 kWh</span>
          </div>
        </div>

        <div className="text-xs text-slate-400 space-y-2 border-t border-slate-800 pt-4">
          <p className="text-slate-300 font-bold">Executive Certification:</p>
          <p>
            "NeuroGuard Spiking Neural Network (SNN) detection engine successfully verified zero unauthorized perimeter breaches during designated restricted monitoring hours. All quadruped animal motion events were correctly categorized and excluded with 98.4% accuracy."
          </p>
        </div>
      </div>
    </div>
  );
};
