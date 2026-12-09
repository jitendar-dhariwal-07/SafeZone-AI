import { useEffect, useState } from 'react'
import { Pencil, Plus, Trash2 } from 'lucide-react'
import { RiskBadge } from '../components/RiskBadge'
import { api, apiUrl } from '../services/api'
import type { Camera, RiskLevel, Zone } from '../types'

export function ZonesPage() {
  const [cameras, setCameras] = useState<Camera[]>([])
  const [selectedCamId, setSelectedCamId] = useState('')
  const [zones, setZones] = useState<Zone[]>([])
  const [points, setPoints] = useState<number[][]>([])
  const [name, setName] = useState('')
  const [severity, setSeverity] = useState<RiskLevel>('HIGH')
  const [isRestricted, setIsRestricted] = useState(true)
  const [isHazardous, setIsHazardous] = useState(true)
  const [requireHelmet, setRequireHelmet] = useState(true)
  const [requireVest, setRequireVest] = useState(true)
  const [editingZoneId, setEditingZoneId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.listCameras().then((cams) => {
      setCameras(cams)
      if (cams.length > 0) setSelectedCamId(cams[0].id)
    })
  }, [])

  const loadZones = async (camId: string) => {
    if (!camId) return
    const list = await api.listZones(camId)
    setZones(list)
  }

  useEffect(() => {
    if (selectedCamId) loadZones(selectedCamId)
  }, [selectedCamId])

  const handleCanvasClick = (e: React.MouseEvent<SVGSVGElement>) => {
    const rect = e.currentTarget.getBoundingClientRect()
    const nx = Number(((e.clientX - rect.left) / rect.width).toFixed(3))
    const ny = Number(((e.clientY - rect.top) / rect.height).toFixed(3))
    setPoints((prev) => [...prev, [nx, ny]])
  }

  const resetForm = () => {
    setEditingZoneId(null)
    setName('')
    setSeverity('HIGH')
    setIsRestricted(true)
    setIsHazardous(true)
    setRequireHelmet(true)
    setRequireVest(true)
    setPoints([])
  }

  const startEdit = (z: Zone) => {
    setEditingZoneId(z.id)
    setName(z.name)
    setSeverity(z.severity)
    setIsRestricted(z.is_restricted)
    setIsHazardous(z.is_hazardous)
    setRequireHelmet(z.required_ppe.includes('helmet'))
    setRequireVest(z.required_ppe.includes('vest'))
    setPoints(z.polygon)
    setError(null)
  }

  const handleCreateOrUpdate = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (points.length < 3) {
      setError('Click at least 3 points on the camera frame to define a polygon zone.')
      return
    }
    try {
      const required_ppe = [
        ...(requireHelmet ? ['helmet'] : []),
        ...(requireVest ? ['vest'] : []),
      ]
      if (editingZoneId) {
        await api.updateZone(editingZoneId, {
          name,
          severity,
          is_restricted: isRestricted,
          is_hazardous: isHazardous,
          required_ppe,
          polygon: points,
        })
      } else {
        await api.createZone({
          camera_id: selectedCamId,
          name,
          severity,
          is_restricted: isRestricted,
          is_hazardous: isHazardous,
          required_ppe,
          polygon: points,
        })
      }
      resetForm()
      await loadZones(selectedCamId)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Admin sign-in required to save zones')
    }
  }

  const handleDelete = async (id: string) => {
    setError(null)
    try {
      await api.deleteZone(id)
      await loadZones(selectedCamId)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Admin sign-in required to delete zones')
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-100">Zone Configuration</h1>
          <p className="text-xs text-slate-400">Draw polygon restricted areas on camera frames and assign PPE rules</p>
        </div>
        <select
          value={selectedCamId}
          onChange={(e) => setSelectedCamId(e.target.value)}
          className="bg-[#121722] border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-100"
        >
          {cameras.map((c) => (
            <option key={c.id} value={c.id}>{c.name}</option>
          ))}
        </select>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-rose-500/15 border border-rose-500/30 text-rose-300 text-xs">{error}</div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Polygon Editor */}
        <div className="lg:col-span-2 bg-[#121722] border border-slate-800 rounded-xl p-4 space-y-3">
          <div className="flex items-center justify-between text-xs">
            <span className="text-slate-300 font-medium">Interactive Polygon Canvas (click frame to add vertices)</span>
            <button
              type="button"
              onClick={() => setPoints([])}
              className="text-slate-400 hover:text-slate-200 underline"
            >
              Clear Points ({points.length})
            </button>
          </div>

          <div className="relative aspect-video bg-[#080a0f] rounded-lg overflow-hidden border border-slate-800">
            {selectedCamId && (
              <img
                src={apiUrl(`/api/monitoring/snapshot/${selectedCamId}`)}
                alt="Camera snapshot"
                className="w-full h-full object-fill select-none pointer-events-none"
              />
            )}
            <svg
              viewBox="0 0 100 100"
              preserveAspectRatio="none"
              onClick={handleCanvasClick}
              className="absolute inset-0 w-full h-full cursor-crosshair"
            >
              {zones.map((z) => (
                <polygon
                  key={z.id}
                  points={z.polygon.map(([x, y]) => `${x * 100},${y * 100}`).join(' ')}
                  fill="rgba(245, 158, 11, 0.18)"
                  stroke="#f59e0b"
                  strokeWidth="0.6"
                />
              ))}
              {points.length > 0 && (
                <polygon
                  points={points.map(([x, y]) => `${x * 100},${y * 100}`).join(' ')}
                  fill="rgba(16, 185, 129, 0.22)"
                  stroke="#10b981"
                  strokeWidth="0.7"
                />
              )}
              {points.map(([x, y], idx) => (
                <circle key={idx} cx={x * 100} cy={y * 100} r="1.2" fill="#10b981" />
              ))}
            </svg>
          </div>
        </div>

        {/* Zone Form & List */}
        <div className="space-y-4">
          <form onSubmit={handleCreateOrUpdate} className="bg-[#121722] border border-slate-800 rounded-xl p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-medium text-slate-200">
                {editingZoneId ? 'Edit Zone' : 'New Restricted Zone'}
              </h2>
              {editingZoneId && (
                <button type="button" onClick={resetForm} className="text-xs text-slate-400 hover:text-slate-200 underline">
                  Cancel
                </button>
              )}
            </div>
            <input
              type="text"
              placeholder="Zone name (e.g. Press Area)"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-100"
            />
            <select
              value={severity}
              onChange={(e) => setSeverity(e.target.value as RiskLevel)}
              className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-100"
            >
              <option value="LOW">LOW Severity</option>
              <option value="MEDIUM">MEDIUM Severity</option>
              <option value="HIGH">HIGH Severity</option>
            </select>
            <div className="grid grid-cols-2 gap-2 text-xs text-slate-300">
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={isRestricted} onChange={(e) => setIsRestricted(e.target.checked)} />
                Restricted
              </label>
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={isHazardous} onChange={(e) => setIsHazardous(e.target.checked)} />
                Hazardous
              </label>
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={requireHelmet} onChange={(e) => setRequireHelmet(e.target.checked)} />
                Req. Helmet
              </label>
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={requireVest} onChange={(e) => setRequireVest(e.target.checked)} />
                Req. Vest
              </label>
            </div>
            <button
              type="submit"
              className="w-full flex items-center justify-center gap-1.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-medium text-white"
            >
              <Plus className="w-3.5 h-3.5" /> {editingZoneId ? 'Update Zone' : 'Save Zone'}
            </button>
          </form>

          <div className="bg-[#121722] border border-slate-800 rounded-xl p-4 space-y-2">
            <h2 className="text-sm font-medium text-slate-200 mb-2">Configured Zones ({zones.length})</h2>
            {zones.map((z) => (
              <div key={z.id} className="p-2.5 rounded-lg bg-[#0b0e14] border border-slate-800 flex items-center justify-between text-xs">
                <div>
                  <div className="font-medium text-slate-200">{z.name}</div>
                  <div className="text-[11px] text-slate-400">PPE: {z.required_ppe.join(', ') || 'None'}</div>
                </div>
                <div className="flex items-center gap-2">
                  <RiskBadge level={z.severity} />
                  <button onClick={() => startEdit(z)} title="Edit zone" className="text-slate-400 hover:text-amber-400">
                    <Pencil className="w-3.5 h-3.5" />
                  </button>
                  <button onClick={() => handleDelete(z.id)} title="Delete zone" className="text-slate-400 hover:text-rose-400">
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
