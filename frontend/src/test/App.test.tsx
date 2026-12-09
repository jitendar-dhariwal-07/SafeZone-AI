import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import '@testing-library/jest-dom/vitest'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { IncidentsPage } from '../pages/IncidentsPage'
import { LiveMonitoringPage } from '../pages/LiveMonitoringPage'
import { OverviewPage } from '../pages/OverviewPage'
import { api } from '../services/api'

describe('SafeZone AI Frontend Pages', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('renders OverviewPage KPIs from API data', async () => {
    vi.spyOn(api, 'overviewAnalytics').mockResolvedValue({
      total_workers_detected: 4,
      total_incidents_today: 2,
      total_incidents: 5,
      ppe_compliance_percentage: 87.5,
      high_risk_incidents: 1,
      active_cameras: 1,
      total_cameras: 2,
      system_fps: 14.8,
      risk_distribution: [
        { name: 'LOW', value: 2 },
        { name: 'MEDIUM', value: 2 },
        { name: 'HIGH', value: 1 },
      ],
    })
    vi.spyOn(api, 'trendAnalytics').mockResolvedValue([])
    vi.spyOn(api, 'violationAnalytics').mockResolvedValue({
      by_violation_type: [],
      by_zone: [],
      repeat_offenders: [],
      camera_performance: [],
    })
    vi.spyOn(api, 'listIncidents').mockResolvedValue([])

    render(
      <MemoryRouter>
        <OverviewPage />
      </MemoryRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Safety Operations Overview')).toBeInTheDocument()
      expect(screen.getByText('87.5%')).toBeInTheDocument()
      expect(screen.getByText('14.8')).toBeInTheDocument()
    })
  })

  it('renders OverviewPage error state on API failure', async () => {
    vi.spyOn(api, 'overviewAnalytics').mockRejectedValue(new Error('Backend unreachable'))
    vi.spyOn(api, 'trendAnalytics').mockResolvedValue([])
    vi.spyOn(api, 'violationAnalytics').mockResolvedValue({
      by_violation_type: [],
      by_zone: [],
      repeat_offenders: [],
      camera_performance: [],
    })
    vi.spyOn(api, 'listIncidents').mockResolvedValue([])

    render(
      <MemoryRouter>
        <OverviewPage />
      </MemoryRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Backend unreachable')).toBeInTheDocument()
    })
  })

  it('renders LiveMonitoringPage controls and camera list', async () => {
    vi.spyOn(api, 'listCameras').mockResolvedValue([
      {
        id: 'cam-demo-01',
        name: 'Assembly Bay A (Demo Feed)',
        source_type: 'demo',
        source_uri: 'demo://assembly-bay-a',
        location: 'North',
        is_active: true,
        status: 'offline',
        fps: 0,
        latency_ms: 0,
        created_at: new Date().toISOString(),
      },
    ])

    render(
      <MemoryRouter>
        <LiveMonitoringPage telemetryByCamera={{}} liveAlerts={[]} />
      </MemoryRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Live Monitoring')).toBeInTheDocument()
      expect(screen.getByText('Start Feed')).toBeInTheDocument()
      expect(screen.getByText('Stop Feed')).toBeInTheDocument()
      expect(screen.getByText('Start All')).toBeInTheDocument()
      expect(screen.getByText('Stop All')).toBeInTheDocument()
    })
  })

  it('renders IncidentsPage with incident rows', async () => {
    vi.spyOn(api, 'listIncidents').mockResolvedValue([
      {
        id: 'inc-1234',
        camera_id: 'cam-demo-01',
        zone_id: null,
        worker_track_id: 7,
        violation_type: 'Missing safety helmet',
        risk_level: 'HIGH',
        risk_score: 75,
        confidence: 0.91,
        explanation: 'Worker ID #07 missing helmet in restricted zone.',
        risk_breakdown: { missing_helmet: 25, restricted_zone: 50 },
        recommended_action: 'Immediate safety inspection',
        has_evidence_image: false,
        has_evidence_video: true,
        status: 'New',
        is_demo: true,
        reviewer_notes: '',
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
    ])

    render(
      <MemoryRouter>
        <IncidentsPage />
      </MemoryRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('inc-1234')).toBeInTheDocument()
      expect(screen.getByText('Missing safety helmet')).toBeInTheDocument()
    })
  })
})
