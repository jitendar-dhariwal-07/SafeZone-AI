import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../services/api'
import type { TrendPoint, ViolationsAnalytics } from '../types'

export function AnalyticsPage() {
  const [trends, setTrends] = useState<TrendPoint[]>([])
  const [violations, setViolations] = useState<ViolationsAnalytics | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([api.trendAnalytics(), api.violationAnalytics()])
      .then(([trendData, violationData]) => {
        setTrends(trendData)
        setViolations(violationData)
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load analytics'))
  }, [])

  if (error) {
    return <div className="sz-card p-4 text-sm text-[#ffdad6]">{error}</div>
  }

  const violationCount = violations?.by_violation_type.reduce((sum, item) => sum + item.count, 0) ?? 0

  return (
    <div className="sz-page space-y-4">
      <header className="sticky top-0 z-20 -mx-4 md:-mx-5 px-4 md:px-5 py-3 bg-[#0b0f0e]/95 backdrop-blur border-b border-[#3e4947]">
        <h1 className="text-[22px] font-semibold tracking-tight">PPE Compliance & Zone Analytics</h1>
        <p className="text-xs text-[#bdc9c6]">Actual incident trends, camera performance, and repeat tracking sessions</p>
      </header>

      <section className="grid grid-cols-1 md:grid-cols-3 gap-3">
        {(violations?.by_violation_type || []).slice(0, 3).map((item) => (
          <article key={item.name} className="sz-card p-4 space-y-3">
            <div className="flex items-center justify-between gap-3">
              <h2 className="text-sm font-semibold">{item.name}</h2>
              <span className="sz-mono text-sm text-[#80d5cb]">{item.count}</span>
            </div>
            <div className="h-2 rounded-full bg-[#313635] overflow-hidden">
              <div
                className="h-full rounded-full bg-[#80d5cb]"
                style={{ width: `${violationCount ? Math.max(4, item.count / violationCount * 100) : 0}%` }}
              />
            </div>
            <p className="text-xs text-[#bdc9c6]">{item.count} recorded incident{item.count === 1 ? '' : 's'} across stored evidence.</p>
          </article>
        ))}
        {violationCount === 0 && (
          <>
            {[1, 2, 3].map((item) => (
              <article key={item} className="sz-card p-4 space-y-2">
                <h2 className="text-sm font-semibold">Violation Category {item}</h2>
                <div className="h-2 rounded-full bg-[#313635]" />
                <p className="text-xs text-[#889391]">No violations recorded yet.</p>
              </article>
            ))}
          </>
        )}
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <section className="lg:col-span-7 sz-card p-4">
          <h2 className="text-base font-semibold mb-4">Daily Incident Trends</h2>
          <div className="h-72">
            {trends.length === 0 ? (
              <div className="h-full flex items-center justify-center text-xs text-[#889391]">No trend data available yet.</div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#3e4947" />
                  <XAxis dataKey="date" stroke="#889391" fontSize={11} />
                  <YAxis stroke="#889391" fontSize={11} allowDecimals={false} />
                  <Tooltip contentStyle={{ backgroundColor: '#0b0f0e', borderColor: '#3e4947', fontSize: 12 }} />
                  <Bar dataKey="high" stackId="risk" fill="#ffb4ab" />
                  <Bar dataKey="medium" stackId="risk" fill="#ffb77d" />
                  <Bar dataKey="low" stackId="risk" fill="#39ff99" />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </section>

        <section className="lg:col-span-5 sz-card p-4 space-y-3">
          <header className="flex items-center justify-between">
            <h2 className="text-base font-semibold">Zone Risk Intelligence</h2>
            <span className="sz-mono text-[10px] text-[#889391]">{violations?.by_zone.length ?? 0} active zones</span>
          </header>
          {(violations?.by_zone || []).length === 0 ? (
            <div className="text-xs text-[#889391] py-10 text-center">No zone incidents recorded yet.</div>
          ) : (
            <div className="space-y-2">
              {violations!.by_zone.map((zone) => (
                <div key={zone.name} className="p-3 rounded-xl bg-[#1c2020] border border-[#3e4947] flex items-center justify-between">
                  <span className="text-sm">{zone.name}</span>
                  <span className="sz-mono text-xs text-[#ffb77d]">{zone.count} incident{zone.count === 1 ? '' : 's'}</span>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      <section className="sz-card p-4">
        <h2 className="text-base font-semibold mb-3">Camera-Wise Performance</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="text-[#889391] border-b border-[#3e4947]">
              <tr>
                <th className="py-3 px-2">Camera</th>
                <th className="py-3 px-2">Status</th>
                <th className="py-3 px-2">FPS</th>
                <th className="py-3 px-2">Latency</th>
                <th className="py-3 px-2">Incidents</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#3e4947]/70">
              {(violations?.camera_performance || []).map((camera) => (
                <tr key={camera.camera_id} className="hover:bg-[#262b2a]/60">
                  <td className="py-3 px-2">{camera.name}</td>
                  <td className="py-3 px-2 text-[#bdc9c6]">{camera.status}</td>
                  <td className="py-3 px-2 sz-mono">{camera.fps.toFixed(1)}</td>
                  <td className="py-3 px-2 sz-mono">{camera.latency_ms.toFixed(1)} ms</td>
                  <td className="py-3 px-2 sz-mono">{camera.incidents}</td>
                </tr>
              ))}
              {(violations?.camera_performance || []).length === 0 && (
                <tr><td colSpan={5} className="py-10 text-center text-[#889391]">No camera performance data available.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
