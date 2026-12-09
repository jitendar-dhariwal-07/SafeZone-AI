import type { IncidentStatus, RiskLevel } from '../types'

export function RiskBadge({ level }: { level: RiskLevel }) {
  const styles: Record<RiskLevel, string> = {
    LOW: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
    MEDIUM: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
    HIGH: 'bg-rose-500/15 text-rose-400 border-rose-500/30',
  }
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold border ${styles[level]}`}>
      {level}
    </span>
  )
}

export function StatusBadge({ status }: { status: IncidentStatus }) {
  const styles: Record<IncidentStatus, string> = {
    New: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
    'Under Review': 'bg-amber-500/15 text-amber-300 border-amber-500/30',
    Resolved: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
    'False Positive': 'bg-slate-500/20 text-slate-300 border-slate-600/40',
  }
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border ${styles[status]}`}>
      {status}
    </span>
  )
}
