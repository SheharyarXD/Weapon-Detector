import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { Link } from 'react-router'
import {
  Shield, AlertTriangle, Target, Crosshair, Activity,
  TrendingUp, Clock, MapPin, Server, Radio
} from 'lucide-react'

interface StatsData {
  total_incidents: number
  today_incidents: number
  avg_threat_score: number
  critical_today: number
  by_threat_level: Record<string, number>
  by_weapon_type: Record<string, number>
}

const THREAT_COLORS: Record<string, string> = {
  LOW: '#4ade80',
  MEDIUM: '#facc15',
  HIGH: '#fb923c',
  CRITICAL: '#ff3333',
}

export default function Dashboard() {
  const [stats, setStats] = useState<StatsData | null>(null)
  useEffect(() => {
    fetchStats()
    const interval = setInterval(fetchStats, 5000)
    return () => clearInterval(interval)
  }, [])

  const fetchStats = async () => {
    try {
      const res = await fetch('/api/stats/dashboard')
      if (res.ok) {
        const data = await res.json()
        setStats(data)
      } else {
        throw new Error('Failed to fetch stats')
      }
    } catch (e) {
      console.error('Stats fetch error:', e)
    }
  }

  const statCards = [
    { label: 'TOTAL INCIDENTS', value: stats?.total_incidents || 0, icon: Shield, color: '#ffb000' },
    { label: 'TODAY', value: stats?.today_incidents || 0, icon: Clock, color: '#00f0ff' },
    { label: 'AVG THREAT SCORE', value: stats?.avg_threat_score || 0, icon: Target, color: '#fb923c', suffix: '/100' },
    { label: 'CRITICAL ALERTS', value: stats?.critical_today || 0, icon: AlertTriangle, color: '#ff3333' },
  ]

  const threatDistribution = stats?.by_threat_level
    ? Object.entries(stats.by_threat_level).map(([level, count]) => ({
        level, count, color: THREAT_COLORS[level] || '#8b8b8b',
      }))
    : []

  const weaponDistribution = stats?.by_weapon_type
    ? Object.entries(stats.by_weapon_type).map(([weapon, count]) => ({
        weapon: weapon.toUpperCase(), count,
      }))
    : []

  return (
    <div className="pt-16 min-h-screen bg-[#050505]">
      <div className="p-6 max-w-7xl mx-auto">
        <div className="mb-6">
          <h1 className="font-display text-2xl tracking-wider text-[#fbfbfb]">
            DASHBOARD <span className="text-[#8b8b8b] text-sm">// OVERVIEW</span>
          </h1>
          <p className="text-[#8b8b8b] text-xs mt-1">Real-time surveillance metrics and system status</p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          {statCards.map((card, i) => {
            const Icon = card.icon
            return (
              <motion.div
                key={card.label}
                className="bg-[#111111] panel-border p-4"
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.1 }}
              >
                <div className="flex items-center justify-between mb-3">
                  <span className="text-[#8b8b8b] text-[10px] tracking-wider">{card.label}</span>
                  <Icon size={16} style={{ color: card.color }} />
                </div>
                <div className="font-display text-3xl" style={{ color: card.color }}>
                  {typeof card.value === 'number' ? card.value.toLocaleString() : card.value}
                  {card.suffix && <span className="text-sm">{card.suffix}</span>}
                </div>
              </motion.div>
            )
          })}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <motion.div className="bg-[#111111] panel-border p-4" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.4 }}>
            <div className="text-[#8b8b8b] text-xs mb-4 flex items-center gap-2">
              <Crosshair size={12} />
              THREAT DISTRIBUTION
            </div>
            <div className="space-y-3">
              {threatDistribution.map((item) => (
                <div key={item.level}>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-[#8b8b8b] uppercase">{item.level}</span>
                    <span style={{ color: item.color }}>{item.count}</span>
                  </div>
                  <div className="h-3 bg-[#1a1a1a]">
                    <motion.div className="h-full" style={{ backgroundColor: item.color }}
                      initial={{ width: 0 }}
                      animate={{ width: `${(item.count / (stats?.total_incidents || 1)) * 100}%` }}
                      transition={{ duration: 0.8, ease: 'easeOut' }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </motion.div>

          <motion.div className="bg-[#111111] panel-border p-4" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.5 }}>
            <div className="text-[#8b8b8b] text-xs mb-4 flex items-center gap-2">
              <Target size={12} />
              WEAPON FREQUENCY
            </div>
            <div className="space-y-3">
              {weaponDistribution.map((item) => (
                <div key={item.weapon}>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-[#8b8b8b]">{item.weapon}</span>
                    <span className="text-[#fbfbfb]">{item.count}</span>
                  </div>
                  <div className="h-3 bg-[#1a1a1a]">
                    <motion.div className="h-full bg-[#00f0ff]"
                      initial={{ width: 0 }}
                      animate={{ width: `${(item.count / (stats?.total_incidents || 1)) * 100}%` }}
                      transition={{ duration: 0.8, ease: 'easeOut' }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </motion.div>

          <motion.div className="bg-[#111111] panel-border p-4" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.6 }}>
            <div className="text-[#8b8b8b] text-xs mb-4 flex items-center gap-2">
              <Activity size={12} />
              QUICK ACTIONS
            </div>
            <div className="space-y-2">
              <Link to="/" className="block w-full bg-[#1a1a1a] hover:bg-[#ffb000] hover:text-[#050505] text-[#8b8b8b] text-xs py-3 px-4 transition-colors flex items-center gap-2">
                <Radio size={12} /> START LIVE MONITORING
              </Link>
              <Link to="/incidents" className="block w-full bg-[#1a1a1a] hover:bg-[#ffb000] hover:text-[#050505] text-[#8b8b8b] text-xs py-3 px-4 transition-colors flex items-center gap-2">
                <AlertTriangle size={12} /> VIEW INCIDENT REPORTS
              </Link>
              <Link to="/analytics" className="block w-full bg-[#1a1a1a] hover:bg-[#ffb000] hover:text-[#050505] text-[#8b8b8b] text-xs py-3 px-4 transition-colors flex items-center gap-2">
                <TrendingUp size={12} /> OPEN ANALYTICS
              </Link>
              <Link to="/datasets" className="block w-full bg-[#1a1a1a] hover:bg-[#ffb000] hover:text-[#050505] text-[#8b8b8b] text-xs py-3 px-4 transition-colors flex items-center gap-2">
                <Server size={12} /> MANAGE DATASETS
              </Link>
            </div>
          </motion.div>
        </div>

        <motion.div className="mt-4 bg-[#111111] panel-border p-4" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.7 }}>
          <div className="text-[#8b8b8b] text-xs mb-4 flex items-center gap-2">
            <MapPin size={12} /> ACTIVE CAMERA FEEDS
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-3">
            {[
              { id: 'CAM-001', name: 'Lobby Main', status: 'online' },
              { id: 'CAM-002', name: 'Parking L1', status: 'online' },
              { id: 'CAM-003', name: 'Elevator A', status: 'online' },
              { id: 'CAM-004', name: 'Server Room', status: 'warning' },
              { id: 'CAM-005', name: 'Rooftop', status: 'offline' },
            ].map((cam) => (
              <div key={cam.id} className="bg-[#1a1a1a] p-3 border border-[#2a2a2a]">
                <div className="flex items-center gap-2 mb-2">
                  <div className="w-2 h-2" style={{ background: cam.status === 'online' ? '#4ade80' : cam.status === 'warning' ? '#facc15' : '#ff3333' }} />
                  <span className="text-[10px] text-[#8b8b8b]">{cam.id}</span>
                </div>
                <div className="text-xs text-[#fbfbfb]">{cam.name}</div>
                <div className="text-[10px] text-[#8b8b8b] mt-1 uppercase">{cam.status}</div>
              </div>
            ))}
          </div>
        </motion.div>
      </div>
    </div>
  )
}
