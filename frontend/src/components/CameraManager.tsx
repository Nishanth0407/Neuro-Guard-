import React, { useState } from 'react';
import { Camera, Plus, Trash2, Clock, CheckCircle, Video, Server } from 'lucide-react';

interface CameraManagerProps {
  cameras: any[];
  onAddCamera: (cam: any) => void;
  onDeleteCamera: (camId: string) => void;
}

export const CameraManager: React.FC<CameraManagerProps> = ({
  cameras,
  onAddCamera,
  onDeleteCamera,
}) => {
  const [name, setName] = useState('');
  const [location, setLocation] = useState('');
  const [type, setType] = useState('simulated');
  const [restrictedStart, setRestrictedStart] = useState('22:00');
  const [restrictedEnd, setRestrictedEnd] = useState('06:00');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !location) return;
    onAddCamera({
      name,
      location,
      type,
      restricted_start: restrictedStart,
      restricted_end: restrictedEnd,
    });
    setName('');
    setLocation('');
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="p-4 rounded-2xl glass-panel flex justify-between items-center">
        <div>
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <Camera className="w-5 h-5 text-cyber-cyan" />
            Camera & Stream Management
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Configure CCTV, IP RTSP streams, USB Webcams, and set restricted intrusion hours per channel.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Add Camera Form */}
        <div className="p-5 rounded-2xl glass-panel space-y-4">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 border-b border-slate-800 pb-3">
            <Plus className="w-4 h-4 text-cyber-cyan" />
            Add Security Stream Source
          </h3>

          <form onSubmit={handleSubmit} className="space-y-3 text-xs">
            <div>
              <label className="block text-slate-400 font-mono mb-1">Camera Name</label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Vault East Corridor"
                className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-white focus:outline-none focus:border-cyber-cyan"
                required
              />
            </div>

            <div>
              <label className="block text-slate-400 font-mono mb-1">Location Zone</label>
              <input
                type="text"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="e.g. Building C - Level 1"
                className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-white focus:outline-none focus:border-cyber-cyan"
                required
              />
            </div>

            <div>
              <label className="block text-slate-400 font-mono mb-1">Stream Input Type</label>
              <select
                value={type}
                onChange={(e) => setType(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-white focus:outline-none focus:border-cyber-cyan"
              >
                <option value="simulated">SNN Simulated Perimeter Stream</option>
                <option value="webcam">USB / Integrated Webcam</option>
                <option value="rtsp">IP Camera RTSP (rtsp://192.168.1.100)</option>
              </select>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-slate-400 font-mono mb-1">Restricted Start</label>
                <input
                  type="time"
                  value={restrictedStart}
                  onChange={(e) => setRestrictedStart(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-white focus:outline-none focus:border-cyber-cyan"
                />
              </div>
              <div>
                <label className="block text-slate-400 font-mono mb-1">Restricted End</label>
                <input
                  type="time"
                  value={restrictedEnd}
                  onChange={(e) => setRestrictedEnd(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-white focus:outline-none focus:border-cyber-cyan"
                />
              </div>
            </div>

            <button
              type="submit"
              className="w-full py-2.5 rounded-xl font-bold bg-gradient-to-r from-cyber-cyan to-cyber-violet text-black hover:opacity-90 transition-all shadow-lg shadow-cyber-cyan/20"
            >
              Add Camera Channel
            </button>
          </form>
        </div>

        {/* Existing Cameras Table */}
        <div className="lg:col-span-2 p-5 rounded-2xl glass-panel space-y-4">
          <h3 className="text-sm font-bold text-white border-b border-slate-800 pb-3">
            Active Camera Inventory ({cameras.length})
          </h3>

          <div className="space-y-3">
            {cameras.map((cam) => (
              <div
                key={cam.id}
                className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 flex items-center justify-between gap-4 hover:border-slate-700 transition-all"
              >
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-slate-800 flex items-center justify-center text-cyber-cyan border border-slate-700">
                    <Video className="w-5 h-5" />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <h4 className="text-sm font-bold text-white">{cam.name}</h4>
                      <span className="px-2 py-0.5 text-[10px] font-mono rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                        {cam.status}
                      </span>
                    </div>
                    <p className="text-xs text-slate-400 font-mono flex items-center gap-2 mt-0.5">
                      <span>{cam.location}</span>
                      <span className="text-cyber-amber">Restricted: {cam.restricted_start} – {cam.restricted_end}</span>
                      {cam.roi && Array.isArray(cam.roi) && cam.roi.length >= 3 && (
                        <>
                          <span>•</span>
                          <span className="text-cyber-cyan font-semibold">ROI: {cam.roi.length} pts</span>
                        </>
                      )}
                    </p>
                  </div>
                </div>

                <button
                  onClick={() => onDeleteCamera(cam.id)}
                  className="p-2 rounded-lg bg-slate-800 text-slate-400 hover:text-cyber-rose hover:bg-cyber-rose/10 transition-all"
                  title="Remove Camera"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
