import { useEffect, useState } from 'react'
import { Activity, Play, Radar, Square, Users, Video } from 'lucide-react'
import { RiskBadge } from '../components/RiskBadge'
import type { LiveIncidentAlert } from '../hooks/useWebSocket'
import { api, apiUrl } from '../services/api'
import type { Camera, LiveTelemetry } from '../types'

interface LiveMonitoringPageProps {
  telemetryByCamera: Record<string, LiveTelemetry>
  liveAlerts: LiveIncidentAlert[]
}

export function LiveMonitoringPage({ telemetryByCamera, liveAlerts }: LiveMonitoringPageProps) {
  const [cameras, setCameras] = useState<Camera[]>([])
  const [selectedCamId, setSelectedCamId] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const refreshCameras = async () => {
    try {
      const list = await api.listCameras()
      setCameras(list)
      setSelectedCamId((current) => current || list[0]?.id || '')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load cameras')
    }
  }

  useEffect(() => {
    refreshCameras()
    const timer = window.setInterval(refreshCameras, 4000)
    return () => window.clearInterval(timer)
  }, [])

  const selectedCam = cameras.find((camera) => camera.id === selectedCamId)
  const telemetry = selectedCamId ? telemetryByCamera[selectedCamId] : undefined
  const isRunning = selectedCam?.status === 'online' || selectedCam?.status === 'starting' || Boolean(telemetry)

  const handleStart = async (cameraId?: string) => {
    setBusy(true)
    setError(null)
    try {
      await api.startMonitoring(cameraId)
      await refreshCameras()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to start monitoring')
    } finally {
      setBusy(false)
    }
  }

  const handleStop = async (cameraId?: string) => {
    setBusy(true)
    setError(null)
    try {
      await api.stopMonitoring(cameraId)
      await refreshCameras()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to stop monitoring')
    } finally {
      setBusy(false)
    }
  }

  const workerCount = telemetry?.active_workers ?? 0
  const fps = telemetry?.fps ?? selectedCam?.fps ?? 0
  const latency = telemetry?.inference_latency_ms ?? selectedCam?.latency_ms ?? 0

  return (
    <div className="sz-page space-y-4">
      <header className="sticky top-0 z-20 -mx-4 md:-mx-5 px-4 md:px-5 py-3 mb-1 bg-[#0b0f0e]/95 backdrop-blur border-b border-[#3e4947] flex flex-col xl:flex-row xl:items-center justify-between gap-3">
        <div>
          <h1 className="text-[22px] font-semibold tracking-tight">Live Monitoring</h1>
          <p className="text-xs text-[#bdc9c6]">Live Command · {selectedCam?.location || 'No location assigned'}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={selectedCamId}
            onChange={(event) => setSelectedCamId(event.target.value)}
            className="sz-field px-3 py-2 text-xs"
          >
            {cameras.map((camera) => (
              <option key={camera.id} value={camera.id}>{camera.name} ({camera.status})</option>
            ))}
          </select>
          <button
            onClick={() => handleStart(selectedCamId)}
            disabled={busy || !selectedCamId}
            className="sz-primary-button px-3.5 py-2 text-xs font-medium inline-flex items-center gap-1.5 disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5" /> Start Feed
          </button>
          <button
            onClick={() => handleStop(selectedCamId)}
            disabled={busy || !selectedCamId}
            className="sz-secondary-button px-3.5 py-2 text-xs font-medium inline-flex items-center gap-1.5 disabled:opacity-50"
          >
            <Square className="w-3.5 h-3.5" /> Stop Feed
          </button>
          <button onClick={() => handleStart()} disabled={busy} className="sz-primary-button px-3 py-2 text-xs disabled:opacity-50">Start All</button>
          <button onClick={() => handleStop()} disabled={busy} className="sz-secondary-button px-3 py-2 text-xs disabled:opacity-50">Stop All</button>
        </div>
      </header>

      {error && (
        <div className="px-4 py-3 rounded-xl border border-[#93000a] bg-[#93000a]/25 text-xs text-[#ffdad6]">{error}</div>
      )}

      <section className="grid grid-cols-2 xl:grid-cols-4 gap-3">
        {[
          { label: 'Anonymous Tracks', value: workerCount, detail: 'Privacy masked', icon: Users, accent: '#39ff99' },
          { label: 'PPE Compliance', value: `${telemetry?.compliance_rate?.toFixed(1) ?? '100.0'}%`, detail: `${telemetry?.compliant_workers ?? 0} compliant`, icon: Activity, accent: '#39ff99' },
          { label: 'Inference FPS', value: fps.toFixed(1), detail: telemetry?.resolution || 'Waiting', icon: Radar, accent: '#ffb77d' },
          { label: 'Inference Latency', value: `${latency.toFixed(1)} ms`, detail: telemetry?.vision_mode || 'auto', icon: Video, accent: '#39ff99' },
        ].map(({ label, value, detail, icon: Icon, accent }) => (
          <article key={label} className="sz-card p-4 flex flex-col justify-between min-h-28">
            <div className="flex items-center justify-between">
              <span className="sz-kicker">{label}</span>
              <Icon className="w-4 h-4" style={{ color: accent }} />
            </div>
            <div className="mt-3">
              <div className="text-2xl font-semibold tracking-tight" style={{ color: accent }}>{value}</div>
              <div className="sz-mono text-[11px] text-[#bdc9c6] mt-1">{detail}</div>
            </div>
          </article>
        ))}
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-8 space-y-4">
          <section className="sz-card p-4 space-y-3">
            <header className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-base font-semibold">Near-Miss Radar · Spatial Worker Map</h2>
                <p className="text-xs text-[#bdc9c6]">Live anonymous tracking positions · image-space proximity only</p>
              </div>
              <span className={`px-2.5 py-1 rounded-full text-[11px] font-medium ${isRunning ? 'bg-[#14532d] text-[#dcfce7]' : 'bg-[#262b2a] text-[#bdc9c6]'}`}>
                {isRunning ? 'STREAM ACTIVE' : 'STREAM OFFLINE'}
              </span>
            </header>

            <svg viewBox="0 0 800 340" role="img" aria-label="Anonymous worker tracking positions" className="w-full rounded-xl border border-[#3e4947] bg-[#0b0f0e]">
              <defs>
                <pattern id="sz-grid" width="40" height="40" patternUnits="userSpaceOnUse">
                  <path d="M40 0H0V40" fill="none" stroke="#3e4947" strokeOpacity=".5" strokeWidth=".8" />
                </pattern>
              </defs>
              <rect width="800" height="340" fill="url(#sz-grid)" />
              {(telemetry?.workers || []).map((worker, index) => {
                const x = 120 + ((worker.track_id * 137 + index * 83) % 560)
                const y = 90 + ((worker.track_id * 71 + index * 47) % 190)
                const color = worker.risk_level === 'HIGH' ? '#ffb4ab' : worker.risk_level === 'MEDIUM' ? '#ffb77d' : '#39ff99'
                return (
                  <g key={worker.track_id} transform={`translate(${x} ${y})`}>
                    <circle r="24" fill={color} fillOpacity=".12" stroke={color} strokeOpacity=".45" />
                    <circle r="7" fill={color} />
                    <text y="-16" textAnchor="middle" fill={color} className="sz-mono" fontSize="11">WRK-{String(worker.track_id).padStart(3, '0')}</text>
                  </g>
                )
              })}
              {workerCount === 0 && (
                <text x="400" y="170" textAnchor="middle" fill="#889391" className="sz-mono" fontSize="12">WAITING FOR TRACKED WORKERS</text>
              )}
            </svg>
          </section>

          <section className="sz-card p-4 space-y-3">
            <header className="flex items-center justify-between">
              <div>
                <h2 className="text-base font-semibold">Live OpenCV + YOLO Stream</h2>
                <p className="text-xs text-[#bdc9c6]">{selectedCam?.name || 'No camera selected'} · {selectedCam?.source_type || '—'}</p>
              </div>
              {selectedCam?.source_type === 'demo' && (
                <span className="px-2 py-1 rounded-full text-[10px] font-bold bg-[#4d2600] text-[#ffdcc3]">DEMO FEED</span>
              )}
            </header>
            <div className="relative aspect-video rounded-xl overflow-hidden border border-[#3e4947] bg-[#0b0f0e] flex items-center justify-center">
              {selectedCamId && isRunning ? (
                <img src={apiUrl(`/api/monitoring/stream/${selectedCamId}`)} alt="Live annotated camera stream" className="w-full h-full object-contain" />
              ) : (
                <div className="text-center space-y-2 p-6">
                  <Video className="w-10 h-10 text-[#889391] mx-auto" />
                  <div className="text-sm">Camera feed is offline</div>
                  <div className="text-xs text-[#889391]">Start the feed to begin real-time monitoring.</div>
                </div>
              )}
            </div>
          </section>
        </div>

        <aside className="lg:col-span-4 space-y-4">
          <section className="sz-card p-4 h-full space-y-3">
            <header className="flex items-center justify-between">
              <div>
                <h2 className="text-base font-semibold">Real-Time Risk Queue</h2>
                <p className="text-xs text-[#bdc9c6]">Verified incident notifications</p>
              </div>
              <span className="sz-mono min-w-6 h-6 px-2 rounded-full bg-[#93000a] text-[#ffdad6] flex items-center justify-center text-xs">{liveAlerts.length}</span>
            </header>

            <div className="space-y-2 max-h-[560px] overflow-y-auto">
              {liveAlerts.length === 0 ? (
                <div className="text-xs text-[#889391] py-10 text-center">Listening for confirmed incidents...</div>
              ) : liveAlerts.map((alert) => (
                <article key={alert.id} className="rounded-xl border border-[#3e4947] bg-[#1c2020] p-3 space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <RiskBadge level={alert.risk_level} />
                    <span className="sz-mono text-[10px] text-[#889391]">{new Date(alert.created_at).toLocaleTimeString()}</span>
                  </div>
                  <h3 className="text-sm font-semibold">{alert.violation_type}</h3>
                  <p className="text-xs text-[#bdc9c6] leading-relaxed">{alert.explanation}</p>
                </article>
              ))}
            </div>
          </section>
        </aside>
      </div>
    </div>
  )
}
