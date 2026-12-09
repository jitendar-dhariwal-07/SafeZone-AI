import { useEffect, useState } from 'react'
import { Plus, Save, Trash2, Upload } from 'lucide-react'
import { api } from '../services/api'
import type { Camera, RuntimeSettings } from '../types'

interface SettingsPageProps {
  onSettingsSaved?: (updated: RuntimeSettings) => void
}

export function SettingsPage({ onSettingsSaved }: SettingsPageProps) {
  const [settings, setSettings] = useState<RuntimeSettings | null>(null)
  const [cameras, setCameras] = useState<Camera[]>([])
  const [camName, setCamName] = useState('')
  const [camType, setCamType] = useState<'webcam' | 'rtsp' | 'demo'>('rtsp')
  const [camUri, setCamUri] = useState('')
  const [camLoc, setCamLoc] = useState('')
  const [uploadName, setUploadName] = useState('')
  const [uploadFile, setUploadFile] = useState<File | null>(null)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const loadAll = async () => {
    try {
      const [s, c] = await Promise.all([api.getSettings(), api.listCameras()])
      setSettings(s)
      setCameras(c)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load settings')
    }
  }

  useEffect(() => {
    loadAll()
  }, [])

  const handleSaveSettings = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!settings) return
    setError(null)
    setMessage(null)
    try {
      const updated = await api.updateSettings(settings)
      setSettings(updated)
      onSettingsSaved?.(updated)
      setMessage('Configuration saved successfully.')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Admin sign-in required to save settings')
    }
  }

  const handleAddCamera = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    try {
      await api.createCamera({ name: camName, source_type: camType, source_uri: camUri, location: camLoc })
      setCamName('')
      setCamUri('')
      setCamLoc('')
      await loadAll()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Admin sign-in required to add camera')
    }
  }

  const handleUploadVideo = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!uploadFile) return
    setError(null)
    try {
      const fd = new FormData()
      fd.append('name', uploadName || uploadFile.name)
      fd.append('location', 'Uploaded Video')
      fd.append('file', uploadFile)
      await api.uploadVideoCamera(fd)
      setUploadName('')
      setUploadFile(null)
      await loadAll()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to upload video')
    }
  }

  const handleDeleteCamera = async (id: string) => {
    setError(null)
    try {
      await api.deleteCamera(id)
      await loadAll()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Admin sign-in required to delete camera')
    }
  }

  if (!settings) return <div className="text-sm text-slate-400">Loading settings...</div>

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-100">System Configuration</h1>
        <p className="text-xs text-slate-400">Camera sources, model weights, Near-Miss Radar weights, and database status</p>
      </div>

      {error && <div className="p-3 rounded-lg bg-rose-500/15 border border-rose-500/30 text-rose-300 text-xs">{error}</div>}
      {message && <div className="p-3 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs">{message}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* AI & Near-Miss Radar Settings */}
        <form onSubmit={handleSaveSettings} className="bg-[#121722] border border-slate-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-medium text-slate-200">Vision & Near-Miss Radar Parameters</h2>
            <span className="text-[11px] px-2 py-0.5 rounded bg-slate-800 text-slate-300">
              DB: {settings.database_mode}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <label className="block text-slate-400 mb-1">Vision Mode</label>
              <select
                value={settings.vision_mode}
                onChange={(e) => setSettings({ ...settings, vision_mode: e.target.value })}
                className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100"
              >
                <option value="auto">auto</option>
                <option value="onnx">onnx</option>
                <option value="yolo">yolo</option>
                <option value="demo">demo</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Confidence Threshold</label>
              <input
                type="number"
                step="0.05"
                min="0.1"
                max="0.95"
                value={settings.confidence_threshold}
                onChange={(e) => setSettings({ ...settings, confidence_threshold: Number(e.target.value) })}
                className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Verification Frames</label>
              <input
                type="number"
                min="1"
                max="20"
                value={settings.verification_frames}
                onChange={(e) => setSettings({ ...settings, verification_frames: Number(e.target.value) })}
                className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Alert Cooldown (sec)</label>
              <input
                type="number"
                min="1"
                max="300"
                value={settings.alert_cooldown_seconds}
                onChange={(e) => setSettings({ ...settings, alert_cooldown_seconds: Number(e.target.value) })}
                className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Frame Skip (CPU tuning)</label>
              <input
                type="number"
                min="1"
                max="10"
                value={settings.frame_skip}
                onChange={(e) => setSettings({ ...settings, frame_skip: Number(e.target.value) })}
                className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Evidence Retention (days)</label>
              <input
                type="number"
                min="1"
                max="365"
                value={settings.evidence_retention_days}
                onChange={(e) => setSettings({ ...settings, evidence_retention_days: Number(e.target.value) })}
                className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100"
              />
            </div>
            <div className="col-span-2">
              <label className="block text-slate-400 mb-1">PPE Model Path (.onnx / .pt)</label>
              <input
                type="text"
                value={settings.ppe_model_path}
                onChange={(e) => setSettings({ ...settings, ppe_model_path: e.target.value })}
                className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100 font-mono"
              />
            </div>
          </div>

          <div className="pt-2 border-t border-slate-800 space-y-2">
            <div className="text-xs font-medium text-slate-300">Near-Miss Radar Risk Weights</div>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5 text-xs">
              <div>
                <label className="block text-slate-400 mb-1">Missing Helmet</label>
                <input
                  type="number"
                  min="0"
                  max="100"
                  value={settings.risk_weight_missing_helmet}
                  onChange={(e) => setSettings({ ...settings, risk_weight_missing_helmet: Number(e.target.value) })}
                  className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-2 py-1 text-slate-100"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Missing Vest</label>
                <input
                  type="number"
                  min="0"
                  max="100"
                  value={settings.risk_weight_missing_vest}
                  onChange={(e) => setSettings({ ...settings, risk_weight_missing_vest: Number(e.target.value) })}
                  className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-2 py-1 text-slate-100"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Restricted Zone</label>
                <input
                  type="number"
                  min="0"
                  max="100"
                  value={settings.risk_weight_restricted_zone}
                  onChange={(e) => setSettings({ ...settings, risk_weight_restricted_zone: Number(e.target.value) })}
                  className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-2 py-1 text-slate-100"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Vehicle Proximity</label>
                <input
                  type="number"
                  min="0"
                  max="100"
                  value={settings.risk_weight_vehicle_proximity}
                  onChange={(e) => setSettings({ ...settings, risk_weight_vehicle_proximity: Number(e.target.value) })}
                  className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-2 py-1 text-slate-100"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Repeat Violation</label>
                <input
                  type="number"
                  min="0"
                  max="100"
                  value={settings.risk_weight_repeat_violation}
                  onChange={(e) => setSettings({ ...settings, risk_weight_repeat_violation: Number(e.target.value) })}
                  className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-2 py-1 text-slate-100"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Proximity Warning (px)</label>
                <input
                  type="number"
                  min="20"
                  max="500"
                  value={settings.proximity_warning_px}
                  onChange={(e) => setSettings({ ...settings, proximity_warning_px: Number(e.target.value) })}
                  className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-2 py-1 text-slate-100"
                />
              </div>
            </div>
          </div>

          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={settings.blur_faces_in_evidence}
              onChange={(e) => setSettings({ ...settings, blur_faces_in_evidence: e.target.checked })}
            />
            Blur worker faces in stored evidence snapshots & clips
          </label>

          <button
            type="submit"
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-medium text-white"
          >
            <Save className="w-3.5 h-3.5" /> Save Configuration
          </button>
        </form>

        {/* Camera Management */}
        <div className="space-y-4">
          <form onSubmit={handleAddCamera} className="bg-[#121722] border border-slate-800 rounded-xl p-5 space-y-3">
            <h2 className="text-sm font-medium text-slate-200">Add Camera / Stream</h2>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <input
                type="text"
                placeholder="Camera Name"
                value={camName}
                onChange={(e) => setCamName(e.target.value)}
                required
                className="bg-[#0b0e14] border border-slate-700 rounded-lg px-3 py-1.5 text-slate-100"
              />
              <select
                value={camType}
                onChange={(e) => setCamType(e.target.value as 'webcam' | 'rtsp' | 'demo')}
                className="bg-[#0b0e14] border border-slate-700 rounded-lg px-3 py-1.5 text-slate-100"
              >
                <option value="rtsp">RTSP / HTTP Stream</option>
                <option value="webcam">Local Webcam (0, 1)</option>
                <option value="demo">Demo Feed</option>
              </select>
            </div>
            <input
              type="text"
              placeholder="Source URI (e.g. rtsp://... or 0 or demo://bay-2)"
              value={camUri}
              onChange={(e) => setCamUri(e.target.value)}
              required
              className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-100"
            />
            <button type="submit" className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200">
              <Plus className="w-3.5 h-3.5" /> Add Camera
            </button>
          </form>

          <form onSubmit={handleUploadVideo} className="bg-[#121722] border border-slate-800 rounded-xl p-5 space-y-3">
            <h2 className="text-sm font-medium text-slate-200">Upload Video Source (.mp4, .avi, .mkv, .mov)</h2>
            <div className="flex flex-col sm:flex-row gap-2 text-xs">
              <input
                type="text"
                placeholder="Feed Label"
                value={uploadName}
                onChange={(e) => setUploadName(e.target.value)}
                className="bg-[#0b0e14] border border-slate-700 rounded-lg px-3 py-1.5 text-slate-100"
              />
              <input
                type="file"
                accept=".mp4,.avi,.mkv,.mov"
                onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
                className="text-slate-400 text-xs"
              />
            </div>
            <button type="submit" disabled={!uploadFile} className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200 disabled:opacity-50">
              <Upload className="w-3.5 h-3.5" /> Upload & Register
            </button>
          </form>

          <div className="bg-[#121722] border border-slate-800 rounded-xl p-4 space-y-2">
            <h2 className="text-sm font-medium text-slate-200">Registered Cameras ({cameras.length})</h2>
            {cameras.map((c) => (
              <div key={c.id} className="flex items-center justify-between p-2.5 rounded-lg bg-[#0b0e14] border border-slate-800 text-xs">
                <div>
                  <div className="font-medium text-slate-200">{c.name}</div>
                  <div className="text-[11px] text-slate-400">{c.source_type} · {c.status}</div>
                </div>
                <button onClick={() => handleDeleteCamera(c.id)} className="text-slate-400 hover:text-rose-400">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
