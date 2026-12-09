import type {
  AuthUser,
  Camera,
  Incident,
  OverviewAnalytics,
  RuntimeSettings,
  TrendPoint,
  ViolationsAnalytics,
  Zone,
} from '../types'

const TOKEN_KEY = 'safezone_auth'
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '') || ''

export function apiUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) return path
  return `${API_BASE_URL}${path}`
}

export function getStoredAuth(): AuthUser | null {
  try {
    const raw = localStorage.getItem(TOKEN_KEY)
    return raw ? (JSON.parse(raw) as AuthUser) : null
  } catch {
    return null
  }
}

export function setStoredAuth(user: AuthUser | null): void {
  if (user) {
    localStorage.setItem(TOKEN_KEY, JSON.stringify(user))
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const auth = getStoredAuth()
  const headers = new Headers(options.headers || {})
  if (!headers.has('Content-Type') && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json')
  }
  if (auth?.token) {
    headers.set('Authorization', `Bearer ${auth.token}`)
  }
  const controller = new AbortController()
  const timeout = window.setTimeout(() => controller.abort(), 15000)
  let res: Response
  try {
    res = await fetch(apiUrl(path), {
      ...options,
      headers,
      signal: options.signal || controller.signal,
    })
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new Error('Request timed out')
    }
    throw err
  } finally {
    window.clearTimeout(timeout)
  }
  if (!res.ok) {
    let detail = `Request failed (${res.status})`
    try {
      const data = await res.json()
      if (data?.detail) detail = String(data.detail)
    } catch {
      // ignore parse error
    }
    throw new Error(detail)
  }
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

async function authenticatedDownload(path: string): Promise<Blob> {
  const auth = getStoredAuth()
  if (!auth?.token) throw new Error('Authentication required')
  const res = await fetch(apiUrl(path), {
    headers: { Authorization: `Bearer ${auth.token}` },
  })
  if (!res.ok) {
    throw new Error(`Download failed (${res.status})`)
  }
  return res.blob()
}

export const api = {
  health: () => request<{ status: string; database_mode: string; vision_mode: string; active_cameras: number }>('/api/health'),

  login: async (username: string, password: string): Promise<AuthUser> => {
    const res = await request<{ access_token: string; username: string; role: 'admin' | 'viewer' }>(
      '/api/auth/login',
      { method: 'POST', body: JSON.stringify({ username, password }) }
    )
    const user: AuthUser = { username: res.username, role: res.role, token: res.access_token }
    setStoredAuth(user)
    return user
  },

  listCameras: () => request<Camera[]>('/api/cameras'),
  getCamera: (cameraId: string) => request<Camera>(`/api/cameras/${cameraId}`),
  createCamera: (payload: { name: string; source_type: string; source_uri: string; location: string }) =>
    request<Camera>('/api/cameras', { method: 'POST', body: JSON.stringify(payload) }),
  uploadVideoCamera: (formData: FormData) =>
    request<Camera>('/api/cameras/upload', { method: 'POST', body: formData }),
  deleteCamera: (cameraId: string) => request<void>(`/api/cameras/${cameraId}`, { method: 'DELETE' }),

  startMonitoring: (cameraId?: string) =>
    request<{ status: string }>('/api/monitoring/start', {
      method: 'POST',
      body: JSON.stringify({ camera_id: cameraId || null }),
    }),
  stopMonitoring: (cameraId?: string) =>
    request<{ status: string }>('/api/monitoring/stop', {
      method: 'POST',
      body: JSON.stringify({ camera_id: cameraId || null }),
    }),
  monitoringStatus: () => request<{ active_count: number; cameras: Record<string, unknown> }>('/api/monitoring/status'),

  listZones: (cameraId?: string) =>
    request<Zone[]>(cameraId ? `/api/zones?camera_id=${encodeURIComponent(cameraId)}` : '/api/zones'),
  createZone: (payload: Omit<Zone, 'id' | 'created_at'>) =>
    request<Zone>('/api/zones', { method: 'POST', body: JSON.stringify(payload) }),
  updateZone: (zoneId: string, payload: Partial<Omit<Zone, 'id' | 'camera_id' | 'created_at'>>) =>
    request<Zone>(`/api/zones/${zoneId}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteZone: (zoneId: string) => request<void>(`/api/zones/${zoneId}`, { method: 'DELETE' }),

  listIncidents: (params?: { search?: string; risk_level?: string; status?: string; sort_by?: string }) => {
    const qs = new URLSearchParams()
    if (params?.search) qs.set('search', params.search)
    if (params?.risk_level) qs.set('risk_level', params.risk_level)
    if (params?.status) qs.set('status', params.status)
    if (params?.sort_by) qs.set('sort_by', params.sort_by)
    const query = qs.toString()
    return request<Incident[]>(query ? `/api/incidents?${query}` : '/api/incidents')
  },
  getIncident: (id: string) => request<Incident>(`/api/incidents/${id}`),
  updateIncident: (id: string, payload: { status: string; reviewer_notes: string }) =>
    request<Incident>(`/api/incidents/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  getIncidentEvidence: (id: string, kind: 'image' | 'video' = 'image') =>
    authenticatedDownload(`/api/incidents/${id}/evidence?kind=${kind}`),
  exportIncidentsCsv: () => authenticatedDownload('/api/incidents/export/csv'),

  overviewAnalytics: () => request<OverviewAnalytics>('/api/analytics/overview'),
  trendAnalytics: () => request<TrendPoint[]>('/api/analytics/trends'),
  violationAnalytics: () => request<ViolationsAnalytics>('/api/analytics/violations'),

  getSettings: () => request<RuntimeSettings>('/api/settings'),
  updateSettings: (payload: Partial<RuntimeSettings>) =>
    request<RuntimeSettings>('/api/settings', { method: 'PUT', body: JSON.stringify(payload) }),
}
