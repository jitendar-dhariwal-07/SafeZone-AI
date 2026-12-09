import { useState } from 'react'
import { Lock, X } from 'lucide-react'
import { api } from '../services/api'
import type { AuthUser } from '../types'

interface AuthModalProps {
  open: boolean
  onClose: () => void
  onAuthenticated: (user: AuthUser) => void
}

export function AuthModal({ open, onClose, onAuthenticated }: AuthModalProps) {
  const [username, setUsername] = useState('admin')
  const [password, setPassword] = useState('safezone-admin')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  if (!open) return null

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const user = await api.login(username, password)
      onAuthenticated(user)
      onClose()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-[#131822] border border-slate-800 rounded-xl w-full max-w-md p-6 shadow-2xl">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2 text-slate-100 font-semibold">
            <Lock className="w-4 h-4 text-amber-400" />
            <span>Operator Authentication</span>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-200">
            <X className="w-4 h-4" />
          </button>
        </div>

        <p className="text-xs text-slate-400 mb-4">
          Admin role is required to modify zones, cameras, incident statuses, and system settings.
        </p>

        {error && (
          <div className="mb-3 p-2.5 rounded bg-rose-500/15 border border-rose-500/30 text-rose-300 text-xs">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Username</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 focus:outline-none focus:border-emerald-500"
              required
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full bg-[#0b0e14] border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 focus:outline-none focus:border-emerald-500"
              required
            />
          </div>
          <div className="text-[11px] text-slate-500">
            Local dev defaults: <code className="text-slate-300">admin / safezone-admin</code> or{' '}
            <code className="text-slate-300">viewer / safezone-viewer</code>
          </div>
          <button
            type="submit"
            disabled={loading}
            className="w-full py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-medium transition disabled:opacity-50"
          >
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>
      </div>
    </div>
  )
}
