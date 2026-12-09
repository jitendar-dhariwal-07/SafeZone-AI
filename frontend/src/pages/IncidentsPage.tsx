import { useEffect, useState } from 'react'
import { Download, Search } from 'lucide-react'
import { RiskBadge, StatusBadge } from '../components/RiskBadge'
import { api } from '../services/api'
import type { Incident, IncidentStatus } from '../types'

export function IncidentsPage() {
  const [incidents, setIncidents] = useState<Incident[]>([])
  const [selected, setSelected] = useState<Incident | null>(null)
  const [search, setSearch] = useState('')
  const [riskFilter, setRiskFilter] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [sortBy, setSortBy] = useState('created_at')
  const [notes, setNotes] = useState('')
  const [newStatus, setNewStatus] = useState<IncidentStatus>('Under Review')
  const [evidenceUrl, setEvidenceUrl] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = async () => {
    try {
      const data = await api.listIncidents({
        search: search || undefined,
        risk_level: riskFilter || undefined,
        status: statusFilter || undefined,
        sort_by: sortBy,
      })
      setIncidents(data)
      if (!selected && data.length > 0) {
        setSelected(data[0])
        setNewStatus(data[0].status)
        setNotes(data[0].reviewer_notes || '')
      }
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load incidents')
    }
  }

  useEffect(() => {
    load()
  }, [search, riskFilter, statusFilter, sortBy])

  useEffect(() => {
    if (!selected?.has_evidence_image) {
      setEvidenceUrl(null)
      return
    }
    let objectUrl: string | null = null
    api.getIncidentEvidence(selected.id, 'image')
      .then((blob) => {
        objectUrl = URL.createObjectURL(blob)
        setEvidenceUrl(objectUrl)
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load evidence'))
    return () => {
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [selected])

  const handleSelect = (incident: Incident) => {
    setSelected(incident)
    setNewStatus(incident.status)
    setNotes(incident.reviewer_notes || '')
    setMessage(null)
  }

  const handleUpdate = async () => {
    if (!selected) return
    setError(null)
    setMessage(null)
    try {
      const updated = await api.updateIncident(selected.id, { status: newStatus, reviewer_notes: notes })
      setSelected(updated)
      setMessage('Incident status updated.')
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Admin sign-in required to update incident')
    }
  }

  const handleExport = async () => {
    try {
      const blob = await api.exportIncidentsCsv()
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = 'safezone_incidents.csv'
      link.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to export incidents')
    }
  }

  return (
    <div className="sz-page space-y-4">
      <header className="sticky top-0 z-20 -mx-4 md:-mx-5 px-4 md:px-5 py-3 bg-[#0b0f0e]/95 backdrop-blur border-b border-[#3e4947] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-[22px] font-semibold tracking-tight">Incident Evidence & Alert Queue</h1>
          <p className="text-xs text-[#bdc9c6]">Authenticated evidence · incident review · audit trail</p>
        </div>
        <button onClick={handleExport} className="sz-secondary-button px-4 py-2 text-xs inline-flex items-center gap-2 self-start sm:self-auto">
          <Download className="w-3.5 h-3.5" /> Export CSV
        </button>
      </header>

      <div className="grid grid-cols-1 sm:grid-cols-4 gap-2 p-3 rounded-xl bg-[#181c1c] border border-[#3e4947]">
        <div className="relative">
          <Search className="w-3.5 h-3.5 text-[#889391] absolute left-3 top-2.5" />
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search incident..."
            className="sz-field w-full pl-8 pr-3 py-2 text-xs"
          />
        </div>
        <select value={riskFilter} onChange={(event) => setRiskFilter(event.target.value)} className="sz-field px-3 py-2 text-xs">
          <option value="">All Risk Levels</option>
          <option value="HIGH">HIGH</option>
          <option value="MEDIUM">MEDIUM</option>
          <option value="LOW">LOW</option>
        </select>
        <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)} className="sz-field px-3 py-2 text-xs">
          <option value="">All Statuses</option>
          <option value="New">New</option>
          <option value="Under Review">Under Review</option>
          <option value="Resolved">Resolved</option>
          <option value="False Positive">False Positive</option>
        </select>
        <select value={sortBy} onChange={(event) => setSortBy(event.target.value)} className="sz-field px-3 py-2 text-xs">
          <option value="created_at">Newest First</option>
          <option value="risk_score">Highest Risk</option>
        </select>
      </div>

      {error && <div className="px-4 py-3 rounded-xl border border-[#93000a] bg-[#93000a]/25 text-xs text-[#ffdad6]">{error}</div>}
      {message && <div className="px-4 py-3 rounded-xl border border-[#14532d] bg-[#14532d]/30 text-xs text-[#dcfce7]">{message}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
        <section className="lg:col-span-7 sz-card p-4 overflow-x-auto">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-base font-semibold">Recorded Safety Events</h2>
            <span className="sz-mono text-[10px] text-[#889391]">{incidents.length} records</span>
          </div>
          {incidents.length === 0 ? (
            <div className="text-xs text-[#889391] py-12 text-center">No incidents match your filters.</div>
          ) : (
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-[#3e4947] text-[#bdc9c6] uppercase">
                  <th className="py-3 px-2 font-medium">Event ID</th>
                  <th className="py-3 px-2 font-medium">Violation</th>
                  <th className="py-3 px-2 font-medium">Risk</th>
                  <th className="py-3 px-2 font-medium">Status</th>
                  <th className="py-3 px-2 font-medium">Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#3e4947]/70">
                {incidents.map((incident) => (
                  <tr
                    key={incident.id}
                    onClick={() => handleSelect(incident)}
                    className={`cursor-pointer transition-colors ${selected?.id === incident.id ? 'bg-[#262b2a]' : 'hover:bg-[#262b2a]/60'}`}
                  >
                    <td className="py-3 px-2 sz-mono text-[#80d5cb]">{incident.id}</td>
                    <td className="py-3 px-2 text-[#e0e3e1]">{incident.violation_type}</td>
                    <td className="py-3 px-2"><div className="flex items-center gap-1.5"><RiskBadge level={incident.risk_level} /><span className="sz-mono text-[#889391]">{incident.risk_score}</span></div></td>
                    <td className="py-3 px-2"><StatusBadge status={incident.status} /></td>
                    <td className="py-3 px-2 sz-mono text-[#889391]">{new Date(incident.created_at).toLocaleTimeString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        <aside className="lg:col-span-5 sz-card p-4 space-y-4">
          {!selected ? (
            <div className="text-xs text-[#889391] py-16 text-center">Select an incident to inspect evidence and risk details.</div>
          ) : (
            <>
              <header className="flex items-start justify-between gap-3">
                <div>
                  <span className="sz-mono text-[11px] text-[#80d5cb]">{selected.id} · EVIDENCE</span>
                  <h2 className="text-lg font-semibold mt-1">Incident Details</h2>
                </div>
                <RiskBadge level={selected.risk_level} />
              </header>

              {selected.has_evidence_image && evidenceUrl ? (
                <div className="rounded-xl overflow-hidden border border-[#3e4947] bg-[#0b0f0e]">
                  <img src={evidenceUrl} alt="Face-anonymized incident evidence" className="w-full max-h-72 object-contain" />
                  <div className="px-3 py-2 text-[10px] text-[#889391] border-t border-[#3e4947]">FACE-ANONYMIZED EVIDENCE SNAPSHOT</div>
                </div>
              ) : (
                <div className="h-40 rounded-xl border border-[#3e4947] bg-[#0b0f0e] flex items-center justify-center text-xs text-[#889391]">No image evidence available</div>
              )}

              <p className="text-xs text-[#bdc9c6] leading-relaxed">{selected.explanation}</p>

              <div className="rounded-xl border border-[#3e4947] bg-[#1c2020] p-3 space-y-2">
                <div className="text-[11px] font-semibold text-[#bdc9c6]">NEAR-MISS RADAR BREAKDOWN</div>
                {Object.entries(selected.risk_breakdown).map(([key, value]) => (
                  <div key={key} className="flex items-center justify-between text-xs">
                    <span className="text-[#889391]">{key.replace(/_/g, ' ')}</span>
                    <span className="sz-mono text-[#e0e3e1]">+{value}</span>
                  </div>
                ))}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <select value={newStatus} onChange={(event) => setNewStatus(event.target.value as IncidentStatus)} className="sz-field px-3 py-2 text-xs">
                  <option value="New">New</option>
                  <option value="Under Review">Under Review</option>
                  <option value="Resolved">Resolved</option>
                  <option value="False Positive">False Positive</option>
                </select>
                <button onClick={handleUpdate} className="sz-primary-button px-4 py-2 text-xs font-medium">Mark Reviewed</button>
              </div>
              <textarea
                value={notes}
                onChange={(event) => setNotes(event.target.value)}
                rows={3}
                placeholder="Reviewer notes"
                className="sz-field w-full px-3 py-2 text-xs resize-none"
              />
            </>
          )}
        </aside>
      </div>
    </div>
  )
}
