import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import {
  AlertTriangle,
  BarChart3,
  LogIn,
  LogOut,
  MapPin,
  Radar,
  Settings,
  ShieldCheck,
  Wifi,
  WifiOff,
} from 'lucide-react'
import { AuthModal } from '../components/AuthModal'
import { getStoredAuth } from '../services/api'
import type { AuthUser } from '../types'

interface DashboardLayoutProps {
  wsConnected: boolean
  isDemoMode: boolean
}

const navItems = [
  { to: '/', label: 'Overview', icon: ShieldCheck },
  { to: '/live', label: 'Live Command', icon: Radar },
  { to: '/incidents', label: 'Evidence Queue', icon: AlertTriangle },
  { to: '/zones', label: 'Zone Control', icon: MapPin },
  { to: '/analytics', label: 'PPE Analytics', icon: BarChart3 },
  { to: '/settings', label: 'Settings', icon: Settings },
]

export function DashboardLayout({ wsConnected, isDemoMode }: DashboardLayoutProps) {
  const [user, setUser] = useState<AuthUser | null>(() => getStoredAuth())
  const [authOpen, setAuthOpen] = useState(false)

  return (
    <div className="min-h-screen bg-[#101414] text-[#e0e3e1] flex">
      <aside className="hidden md:flex w-20 shrink-0 min-h-screen bg-[#0b0f0e] border-r border-[#3e4947] flex-col items-center justify-between py-4 z-30 sticky top-0 h-screen">
        <div className="flex flex-col items-center gap-6">
          <NavLink to="/" className="w-11 h-11 rounded-lg bg-[#39ff99] text-black flex items-center justify-center" title="SafeZone AI">
            <ShieldCheck className="w-6 h-6" />
          </NavLink>
          <nav aria-label="Primary operations navigation" className="flex flex-col items-center gap-3">
            {navItems.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                title={label}
                className={({ isActive }) =>
                  `relative w-12 h-12 rounded-lg flex items-center justify-center transition-colors ${
                    isActive
                      ? 'bg-[#39ff99] text-black'
                      : 'bg-[#181c1c] text-[#bdc9c6] hover:bg-[#262b2a] hover:text-[#e0e3e1]'
                  }`
                }
              >
                <Icon className="w-5 h-5" />
              </NavLink>
            ))}
          </nav>
        </div>

        <div className="flex flex-col items-center gap-1">
          {wsConnected ? (
            <Wifi className="w-4 h-4 text-[#15803d]" />
          ) : (
            <WifiOff className="w-4 h-4 text-[#ffb77d]" />
          )}
          <span className="sz-mono text-[10px] text-[#bdc9c6]">API</span>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className="md:hidden sticky top-0 z-30 h-14 px-4 flex items-center justify-between bg-[#0b0f0e] border-b border-[#3e4947]">
          <NavLink to="/" className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-[#80d5cb]" />
            <span className="font-semibold">SafeZone AI</span>
          </NavLink>
          <button onClick={() => setAuthOpen(true)} className="text-[#bdc9c6]" title="Account">
            {user ? <LogOut className="w-5 h-5" /> : <LogIn className="w-5 h-5" />}
          </button>
        </header>

        {isDemoMode && (
          <div className="bg-[#4d2600]/55 border-b border-[#d97707]/40 px-4 md:px-5 py-2 text-xs text-[#ffb77d] flex items-center justify-between gap-3">
            <span><strong>DEMO / TEST MODE:</strong> Synthetic pipeline data — custom PPE weights are not loaded.</span>
            <span className="sz-mobile-hide sz-mono text-[10px] uppercase px-2 py-1 rounded-full border border-[#d97707]/50">Demo</span>
          </div>
        )}

        <main className="flex-1 p-4 md:p-5 overflow-y-auto">
          <Outlet />
        </main>

        <nav
          aria-label="Mobile operations navigation"
          className="md:hidden sticky bottom-0 z-30 h-16 px-2 bg-[#0b0f0e]/98 border-t border-[#3e4947] grid grid-cols-6 items-center"
        >
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              title={label}
              className={({ isActive }) =>
                `mx-auto w-11 h-11 rounded-lg flex items-center justify-center ${
                  isActive ? 'bg-[#39ff99] text-black' : 'text-[#bdc9c6]'
                }`
              }
            >
              <Icon className="w-5 h-5" />
            </NavLink>
          ))}
        </nav>
      </div>

      <AuthModal open={authOpen} onClose={() => setAuthOpen(false)} onAuthenticated={setUser} />
    </div>
  )
}
