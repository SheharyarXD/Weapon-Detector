import { useState, useEffect } from 'react'
import { Link, useLocation } from 'react-router'
import { motion } from 'framer-motion'
import { Activity, LayoutDashboard, BarChart3, FileText, Database, Settings } from 'lucide-react'

const NAV_ITEMS = [
  { path: '/', label: 'MONITOR', icon: Activity },
  { path: '/dashboard', label: 'DASHBOARD', icon: LayoutDashboard },
  { path: '/analytics', label: 'ANALYTICS', icon: BarChart3 },
  { path: '/incidents', label: 'INCIDENTS', icon: FileText },
  { path: '/datasets', label: 'DATASETS', icon: Database },
]

export function Header() {
  const location = useLocation()
  const [clock, setClock] = useState(new Date())

  useEffect(() => {
    const timer = setInterval(() => setClock(new Date()), 1000)
    return () => clearInterval(timer)
  }, [])

  const timeStr = clock.toLocaleTimeString('en-US', {
    hour12: false,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })

  const dateStr = clock.toLocaleDateString('en-US', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  })

  return (
    <header className="fixed top-0 left-0 right-0 z-50 h-16 bg-[#111111] border-b border-[#2a2a2a]">
      <div className="h-full flex items-center justify-between px-4">
        <div className="flex items-center gap-3">
          <motion.div
            className="w-2 h-2 bg-[#ffb000]"
            animate={{ opacity: [1, 0.3, 1] }}
            transition={{ duration: 2, repeat: Infinity }}
          />
          <Link to="/" className="font-display text-lg tracking-wider text-[#fbfbfb] hover:text-[#ffb000] transition-colors">
            SENTINEL_AI <span className="text-[#8b8b8b] text-xs">// CORE v.4.0.1</span>
          </Link>
        </div>

        <div className="hidden md:flex items-center gap-4 text-[#8b8b8b] text-xs">
          <span>{dateStr}</span>
          <span className="text-[#ffb000] font-mono-data">{timeStr}</span>
          <span>UTC{clock.getTimezoneOffset() / -60 >= 0 ? '+' : ''}{clock.getTimezoneOffset() / -60}</span>
        </div>

        <nav className="flex items-center gap-1">
          {NAV_ITEMS.map((item) => {
            const isActive = location.pathname === item.path
            const Icon = item.icon
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`relative px-3 py-2 text-xs tracking-wider transition-colors flex items-center gap-1.5 ${
                  isActive ? 'text-[#ffb000]' : 'text-[#8b8b8b] hover:text-[#fbfbfb]'
                }`}
              >
                <Icon size={14} />
                <span className="hidden lg:inline">{item.label}</span>
                {isActive && (
                  <motion.div
                    className="absolute bottom-0 left-0 right-0 h-[2px] bg-[#ffb000]"
                    layoutId="nav-underline"
                  />
                )}
              </Link>
            )
          })}
          <Link
            to="/settings"
            className={`px-3 py-2 text-xs transition-colors ${
              location.pathname === '/settings' ? 'text-[#ffb000]' : 'text-[#8b8b8b] hover:text-[#fbfbfb]'
            }`}
          >
            <Settings size={14} />
          </Link>
        </nav>
      </div>
    </header>
  )
}
