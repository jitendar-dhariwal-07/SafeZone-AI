import { useEffect, useState } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { useWebSocket } from './hooks/useWebSocket'
import { DashboardLayout } from './layouts/DashboardLayout'
import { AnalyticsPage } from './pages/AnalyticsPage'
import { IncidentsPage } from './pages/IncidentsPage'
import { LiveMonitoringPage } from './pages/LiveMonitoringPage'
import { OverviewPage } from './pages/OverviewPage'
import { SettingsPage } from './pages/SettingsPage'
import { ZonesPage } from './pages/ZonesPage'
import { api } from './services/api'

export default function App() {
  const { connected, telemetryByCamera, liveAlerts } = useWebSocket()
  const [isDemoMode, setIsDemoMode] = useState(true)

  useEffect(() => {
    api
      .getSettings()
      .then((s) => setIsDemoMode(s.vision_mode === 'demo' || !s.model_weights_present))
      .catch(() => {})
  }, [])

  return (
    <BrowserRouter>
      <Routes>
        <Route element={<DashboardLayout wsConnected={connected} isDemoMode={isDemoMode} />}>
          <Route path="/" element={<OverviewPage />} />
          <Route
            path="/live"
            element={<LiveMonitoringPage telemetryByCamera={telemetryByCamera} liveAlerts={liveAlerts} />}
          />
          <Route path="/incidents" element={<IncidentsPage />} />
          <Route path="/zones" element={<ZonesPage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route
            path="/settings"
            element={
              <SettingsPage
                onSettingsSaved={(s) => setIsDemoMode(s.vision_mode === 'demo' || !s.model_weights_present)}
              />
            }
          />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
