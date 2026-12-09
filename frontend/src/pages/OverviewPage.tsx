import { useEffect, useState } from 'react'
import { Activity, AlertTriangle, Camera, Gauge, ShieldCheck, Users } from 'lucide-react'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { RiskBadge, StatusBadge } from '../components/RiskBadge'
import { api } from '../services/api'
import type { Incident, OverviewAnalytics, TrendPoint, ViolationsAnalytics } from '../types'

export function OverviewPage() {
  const [overview, setOverview] = useState<OverviewAnalytics | null>(null)
  const [trends, setTrends] = useState<TrendPoint[]>([])
  const [violations, setViolations] = useState<ViolationsAnalytics | null>(null)
  const [recentIncidents, setRecentIncidents] = useState<Incident[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadData = async () => {
    try {
      const [overviewData, trendData, violationData, incidentData] = await Promise.all([
        api.overviewAnalytics(),
        api.trendAnalytics(),
        api.violationAnalytics(),
        api.listIncidents({ sort_by: 'created_at' }),
      ])
      setOverview(overviewData)
      setTrends(trendData)
      setViolations(violationData)
      setRecentIncidents(incidentData.slice(0, 6))
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard overview')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
    const timer = window.setInterval(loadData, 5000)
    return () => window.clearInterval(timer)
  }, [])

  if (loading) return <div className="text-sm text-[#889391]">Loading safety intelligence overview...</div>
  if (error || !overview) {
    return <div className="sz-card p-4 text-sm text-[#ffdad6]">{error || 'Unable to load overview metrics.'}</div>
  }

  const kpis = [
    { label: 'Workers Detected', value: overview.total_workers_detected, icon: Users, accent: '#39ff99' },
    { label: 'Incidents Today', value: overview.total_incidents_today, icon: AlertTriangle, accent: '#ffb77d' },
    { label: 'PPE Compliance', value: `${overview.ppe_compliance_percentage}%`, icon: ShieldCheck, accent: '#39ff99' },
    { label: 'High-Risk Incidents', value: overview.high_risk_incidents, icon: Activity, accent: '#ffb4ab' },
    { label: 'Active Cameras', value: `${overview.active_cameras} / ${overview.total_cameras}`, icon: Camera, accent: '#39ff99' },
    { label: 'System FPS', value: overview.system_fps.toFixed(1), icon: Gauge, accent: '#e0e3e1' },
  ]

  return (
    <div className="sz-page space-y-4">
      <header className="sticky top-0 z-20 -mx-4 md:-mx-5 px-4 md:px-5 py-3 bg-[#0b0f0e]/95 backdrop-blur border-b border-[#3e4947]">
        <h1 className="text-[22px] font-semibold tracking-tight">Safety Operations Overview</h1>
        <p className="text-xs text-[#bdc9c6]">Live PPE compliance, restricted zones, and Near-Miss Radar</p>
      </header>

      <section className="grid grid-cols-2 lg:grid-cols-6 gap-3">
        {kpis.map(({ label, value, icon: Icon, accent }) => (
          <article key={label} className="sz-card p-4 min-h-28 flex flex-col justify-between">
            <div className="flex items-center justify-between gap-2">
              <span className="sz-kicker">{label}</span>
              <Icon className="w-4 h-4 shrink-0" style={{ color: accent }} />
            </div>
            <div className="text-2xl font-semibold mt-3" style={{ color: accent }}>{value}</div>
          </article>
        ))}
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <section className="lg:col-span-8 sz-card p-4">
          <h2 className="text-base font-semibold mb-4">Incident Trends Over Time</h2>
          <div className="h-72">
            {trends.length === 0 ? (
              <div className="h-full flex items-center justify-center text-xs text-[#889391]">No incident trend data recorded yet.</div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#3e4947" />
                  <XAxis dataKey="date" stroke="#889391" fontSize={11} />
                  <YAxis stroke="#889391" fontSize={11} allowDecimals={false} />
                  <Tooltip contentStyle={{ backgroundColor: '#0b0f0e', borderColor: '#3e4947', fontSize: 12 }} />
                  <Area type="monotone" dataKey="high" stackId="risk" stroke="#ffb4ab" fill="#93000a" fillOpacity=".35" />
                  <Area type="monotone" dataKey="medium" stackId="risk" stroke="#ffb77d" fill="#d97707" fillOpacity=".28" />
                  <Area type="monotone" dataKey="low" stackId="risk" stroke="#39ff99" fill="#6d8f63" fillOpacity=".28" />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>
        </section>

        <section className="lg:col-span-4 sz-card p-4 space-y-3">
          <h2 className="text-base font-semibold">Violation Distribution</h2>
          {(violations?.by_violation_type || []).length === 0 ? (
            <div className="py-16 text-center text-xs text-[#889391]">No violations recorded yet.</div>
          ) : (
            <div className="space-y-2">
              {violations!.by_violation_type.map((item) => (
                <div key={item.name} className="p-3 rounded-xl border border-[#3e4947] bg-[#1c2020] flex items-center justify-between">
                  <span className="text-xs text-[#bdc9c6]">{item.name}</span>
                  <span className="sz-mono text-sm text-[#ffb77d]">{item.count}</span>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      <section className="sz-card p-4">
        <h2 className="text-base font-semibold mb-3">Recent Confirmed Incidents</h2>
        {recentIncidents.length === 0 ? (
          <div className="py-10 text-center text-xs text-[#889391]">No incidents recorded yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-[#889391] border-b border-[#3e4947]">
                <tr>
                  <th className="py-3 px-2">Worker</th>
                  <th className="py-3 px-2">Violation</th>
                  <th className="py-3 px-2">Risk</th>
                  <th className="py-3 px-2">Score</th>
                  <th className="py-3 px-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#3e4947]/70">
                {recentIncidents.map((incident) => (
                  <tr key={incident.id} className="hover:bg-[#262b2a]/60">
                    <td className="py-3 px-2 sz-mono text-[#80d5cb]">#{incident.worker_track_id ?? '--'}</td>
                    <td className="py-3 px-2">{incident.violation_type}</td>
                    <td className="py-3 px-2"><RiskBadge level={incident.risk_level} /></td>
                    <td className="py-3 px-2 sz-mono">{incident.risk_score}</td>
                    <td className="py-3 px-2"><StatusBadge status={incident.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}
