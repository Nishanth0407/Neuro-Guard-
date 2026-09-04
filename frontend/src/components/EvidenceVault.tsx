import React, { useState } from 'react';
import { Eye, ShieldAlert, ShieldCheck, Download, Calendar, Filter, Image as ImageIcon } from 'lucide-react';

interface EvidenceVaultProps {
  events: any[];
}

export const EvidenceVault: React.FC<EvidenceVaultProps> = ({ events }) => {
  const [selectedEvent, setSelectedEvent] = useState<any>(null);
  const [filterType, setFilterType] = useState<string>('ALL');

  const filteredEvents = events.filter((e) => {
    if (filterType === 'HUMAN') return e.label === 'Human';
    if (filterType === 'ANIMAL') return e.label === 'Animal';
    return true;
  });

  return (
    <div className="space-y-6">
      {/* Header & Filter Bar */}
      <div className="p-4 rounded-2xl glass-panel flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <Eye className="w-5 h-5 text-cyber-cyan" />
            Intrusion Evidence Vault & Audit Gallery
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Automated snapshot recordings captured during restricted hours with bio-spike spatial bounding boxes.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Filter className="w-4 h-4 text-slate-400" />
          <button
            onClick={() => setFilterType('ALL')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${filterType === 'ALL' ? 'bg-cyber-cyan text-black' : 'bg-slate-800 text-slate-400'}`}
          >
            All Incidents ({events.length})
          </button>
          <button
            onClick={() => setFilterType('HUMAN')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${filterType === 'HUMAN' ? 'bg-cyber-rose text-white' : 'bg-slate-800 text-slate-400'}`}
          >
            Human Intrusions ({events.filter(e => e.label === 'Human').length})
          </button>
          <button
            onClick={() => setFilterType('ANIMAL')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${filterType === 'ANIMAL' ? 'bg-emerald-500 text-black' : 'bg-slate-800 text-slate-400'}`}
          >
            Animal Motion ({events.filter(e => e.label === 'Animal').length})
          </button>
        </div>
      </div>

      {/* Grid Gallery */}
      {filteredEvents.length === 0 ? (
        <div className="p-12 rounded-2xl glass-panel text-center space-y-3">
          <ImageIcon className="w-12 h-12 text-slate-600 mx-auto" />
          <p className="text-slate-400 text-sm font-mono">No evidence logs recorded yet.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredEvents.map((item) => {
            const isHuman = item.label === 'Human';
            return (
              <div
                key={item.id}
                onClick={() => setSelectedEvent(item)}
                className={`group rounded-2xl overflow-hidden glass-panel cursor-pointer transition-all duration-300 hover:scale-[1.02] border ${
                  isHuman ? 'hover:border-cyber-rose/60' : 'hover:border-emerald-500/60'
                }`}
              >
                {/* Thumbnail Image */}
                <div className="relative aspect-video bg-slate-950 overflow-hidden">
                  <img
                    src={`http://localhost:8000${item.evidence_url}`}
                    alt="Evidence Frame"
                    className="w-full h-full object-cover group-hover:scale-105 transition-all duration-500"
                    onError={(e: any) => {
                      e.target.src = 'https://images.unsplash.com/photo-1557597774-9d273605dfa9?w=600&auto=format&fit=crop';
                    }}
                  />

                  {/* Badge */}
                  <div className="absolute top-3 left-3">
                    <span
                      className={`px-2.5 py-1 rounded-md text-[10px] font-mono font-bold flex items-center gap-1 ${
                        isHuman
                          ? (item.is_restricted_hours ? 'bg-cyber-rose text-white shadow-lg shadow-cyber-rose/30' : 'bg-cyan-700 text-white')
                          : 'bg-emerald-500 text-black font-bold'
                      }`}
                    >
                      {isHuman ? (item.is_restricted_hours ? <ShieldAlert className="w-3 h-3" /> : <ShieldCheck className="w-3 h-3" />) : <ShieldCheck className="w-3 h-3" />}
                      {isHuman ? (item.is_restricted_hours ? 'HUMAN INTRUDER' : 'AUTHORIZED HUMAN') : 'ANIMAL (EXCLUDED)'}
                    </span>
                  </div>
                </div>

                {/* Footer Metadata */}
                <div className="p-4 space-y-2 text-xs font-mono">
                  <div className="flex justify-between items-center text-slate-300 font-bold">
                    <span>{item.camera_name}</span>
                    <span className="text-cyber-cyan">{(item.confidence * 100).toFixed(0)}% Conf</span>
                  </div>

                  <div className="flex items-center gap-1.5 text-slate-400 text-[11px]">
                    <Calendar className="w-3.5 h-3.5 text-slate-500" />
                    <span>{item.timestamp}</span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Detail Modal */}
      {selectedEvent && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-md flex items-center justify-center p-4">
          <div className="max-w-2xl w-full glass-panel p-6 rounded-2xl space-y-4 border border-cyber-border">
            <div className="flex justify-between items-center border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <ShieldAlert className="w-5 h-5 text-cyber-rose" />
                Evidence Record: {selectedEvent.id}
              </h3>
              <button
                onClick={() => setSelectedEvent(null)}
                className="text-slate-400 hover:text-white font-mono"
              >
                ✕ Close
              </button>
            </div>

            <div className="rounded-xl overflow-hidden bg-black aspect-video border border-slate-800">
              <img
                src={`http://localhost:8000${selectedEvent.evidence_url}`}
                alt="Enlarged Evidence"
                className="w-full h-full object-contain"
              />
            </div>

            <div className="grid grid-cols-2 gap-4 text-xs font-mono p-3 rounded-xl bg-slate-900/60 border border-slate-800">
              <div>
                <span className="text-slate-400 block">Target Label</span>
                <span className="text-white font-bold">{selectedEvent.label}</span>
              </div>
              <div>
                <span className="text-slate-400 block">Camera Origin</span>
                <span className="text-cyber-cyan font-bold">{selectedEvent.camera_name}</span>
              </div>
              <div>
                <span className="text-slate-400 block">Timestamp</span>
                <span className="text-slate-200">{selectedEvent.timestamp}</span>
              </div>
              <div>
                <span className="text-slate-400 block">Restricted Status</span>
                <span className={selectedEvent.is_restricted_hours ? "text-cyber-rose font-bold" : "text-emerald-400 font-bold"}>
                  {selectedEvent.is_restricted_hours ? 'ARMED / RESTRICTED HOURS' : 'AUTHORIZED / DAYTIME'}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
