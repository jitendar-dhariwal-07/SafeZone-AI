import { useEffect, useRef, useState } from 'react'
import type { LiveTelemetry } from '../types'

export interface LiveIncidentAlert {
  id: string
  camera_id: string
  worker_track_id: number
  violation_type: string
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH'
  risk_score: number
  explanation: string
  recommended_action: string
  is_demo: boolean
  created_at: string
}

export function useWebSocket() {
  const [connected, setConnected] = useState(false)
  const [telemetryByCamera, setTelemetryByCamera] = useState<Record<string, LiveTelemetry>>({})
  const [liveAlerts, setLiveAlerts] = useState<LiveIncidentAlert[]>([])
  const wsRef = useRef<WebSocket | null>(null)
  const retryRef = useRef<number | null>(null)

  useEffect(() => {
    let unmounted = false

    const connect = () => {
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      const configuredWsBase = (import.meta.env.VITE_WS_BASE_URL as string | undefined)?.replace(/\/$/, '')
      const wsUrl = configuredWsBase
        ? `${configuredWsBase}/ws/live`
        : `${protocol}//${window.location.host}/ws/live`
      const ws = new WebSocket(wsUrl)
      wsRef.current = ws

      ws.onopen = () => {
        if (!unmounted) setConnected(true)
      }

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data)
          if (msg.type === 'telemetry') {
            setTelemetryByCamera((prev) => ({
              ...prev,
              [msg.camera_id]: msg as LiveTelemetry,
            }))
          } else if (msg.type === 'new_incident' && msg.incident) {
            setLiveAlerts((prev) => [msg.incident as LiveIncidentAlert, ...prev].slice(0, 20))
          }
        } catch {
          // ignore malformed messages
        }
      }

      ws.onclose = () => {
        if (unmounted) return
        setConnected(false)
        retryRef.current = window.setTimeout(connect, 3000)
      }

      ws.onerror = () => {
        ws.close()
      }
    }

    connect()
    const pingTimer = window.setInterval(() => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send('ping')
      }
    }, 15000)

    return () => {
      unmounted = true
      window.clearInterval(pingTimer)
      if (retryRef.current) window.clearTimeout(retryRef.current)
      wsRef.current?.close()
    }
  }, [])

  return { connected, telemetryByCamera, liveAlerts }
}
