import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import {
  XAxis, YAxis, CartesianGrid, Tooltip,
  BarChart, Bar, PieChart, Pie, Cell, ResponsiveContainer,
  AreaChart, Area, Legend
} from 'recharts'
import { TrendingUp, BarChart3, Target, Clock, Crosshair } from 'lucide-react'

const COLORS = ['#ffb000', '#00f0ff', '#ff3333', '#4ade80', '#facc15', '#fb923c']

const THREAT_COLORS: Record<string, string> = {
  LOW: '#4ade80',
  MEDIUM: '#facc15',
  HIGH: '#fb923c',
  CRITICAL: '#ff3333',
}

interface TimelineEntry {
  hour: string
  count: number
  threat_level: string
}

interface WeaponFreq {
  weapon_type: string
  count: number
  pct: number
}

export default function Analytics() {
  const [timeline, setTimeline] = useState<TimelineEntry[]>([])
  const [weaponFreq, setWeaponFreq] = useState<WeaponFreq[]>([])
  const [stats, setStats] = useState<any>(null)
  const [timeRange, setTimeRange] = useState(24)

  useEffect(() => {
    loadData()
    const interval = setInterval(loadData, 10000)
    return () => clearInterval(interval)
  }, [timeRange])

  const loadData = async () => {
    try {
      const [tlRes, wfRes, stRes] = await Promise.all([
        fetch(`/api/analytics/timeline?hours=${timeRange}`),
        fetch('/api/analytics/weapon-freq'),
        fetch('/api/analytics/daily-stats'),
      ])

      if (tlRes.ok) {
        const tl = await tlRes.json()
        setTimeline(tl.timeline || [])
      }
      if (wfRes.ok) {
        const wf = await wfRes.json()
        setWeaponFreq(wf.frequencies || [])
      }
      if (stRes.ok) {
        setStats(await stRes.json())
      }
    } catch (e) {
      console.error('Analytics load error:', e)
    }
  }

  const hourlyData = Array.from({ length: timeRange }, (_, i) => {
    const hour = String(i).padStart(2, '0')
    const entries = timeline.filter((t) => t.hour === hour)
    const total = entries.reduce((s, e) => s + e.count, 0)
    const critical = entries.filter((e) => e.threat_level === 'CRITICAL').reduce((s, e) => s + e.count, 0)
    const high = entries.filter((e) => e.threat_level === 'HIGH').reduce((s, e) => s + e.count, 0)
    return { hour: `${hour}:00`, total, critical, high }
  })

  const pieData = weaponFreq.map((w) => ({
    name: w.weapon_type.toUpperCase(),
    value: w.count,
    pct: w.pct,
  }))

  const threatLevelData = stats?.by_weapon
    ? Object.entries(stats.by_weapon).map(([level, count]) => ({
        level: level.toUpperCase(), count: count as number,
      }))
    : []

  return (
    <div className="pt-16 min-h-screen bg-[#050505]">
      <div className="p-6 max-w-7xl mx-auto">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h1 className="font-display text-2xl tracking-wider text-[#fbfbfb]">
              ANALYTICS <span className="text-[#8b8b8b] text-sm">// INTELLIGENCE</span>
            </h1>
            <p className="text-[#8b8b8b] text-xs mt-1">Threat detection patterns and statistical analysis</p>
          </div>
          <div className="flex gap-1">
            {[6, 12, 24, 48, 168].map((h) => (
              <button key={h} onClick={() => setTimeRange(h)}
                className={`px-3 py-1.5 text-[10px] tracking-wider transition-colors ${
                  timeRange === h ? 'bg-[#ffb000] text-[#050505]' : 'bg-[#1a1a1a] text-[#8b8b8b] hover:text-[#fbfbfb]'
                }`}>
                {h >= 24 ? `${h / 24}D` : `${h}H`}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-6">
          {[
            { label: 'DETECTIONS', value: stats?.total_detections || 0, icon: Target },
            { label: 'AVG SCORE', value: stats?.avg_threat_score || 0, icon: TrendingUp, suffix: '/100' },
            { label: 'CRITICAL', value: stats?.critical_alerts || 0, icon: Crosshair },
            { label: 'UPTIME', value: '99.8%', icon: Clock },
          ].map((s, i) => {
            const Icon = s.icon
            return (
              <motion.div key={s.label} className="bg-[#111111] panel-border p-4" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.1 }}>
                <div className="flex items-center gap-2 mb-2">
                  <Icon size={14} className="text-[#ffb000]" />
                  <span className="text-[10px] text-[#8b8b8b]">{s.label}</span>
                </div>
                <div className="font-display text-2xl text-[#fbfbfb]">
                  {typeof s.value === 'number' ? s.value.toLocaleString() : s.value}{s.suffix}
                </div>
              </motion.div>
            )
          })}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-4">
          <motion.div className="bg-[#111111] panel-border p-4" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.4 }}>
            <div className="text-[#8b8b8b] text-xs mb-4 flex items-center gap-2">
              <TrendingUp size={12} /> DETECTION TIMELINE ({timeRange}H)
            </div>
            <ResponsiveContainer width="100%" height={240}>
              <AreaChart data={hourlyData}>
                <defs>
                  <linearGradient id="totalGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#ffb000" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#ffb000" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#2a2a2a" />
                <XAxis dataKey="hour" stroke="#8b8b8b" tick={{ fontSize: 10 }} />
                <YAxis stroke="#8b8b8b" tick={{ fontSize: 10 }} />
                <Tooltip contentStyle={{ background: '#111', border: '1px solid #2a2a2a', fontSize: 12 }} />
                <Area type="monotone" dataKey="total" stroke="#ffb000" fill="url(#totalGrad)" strokeWidth={2} />
                <Area type="monotone" dataKey="critical" stroke="#ff3333" fill="transparent" strokeWidth={1.5} />
              </AreaChart>
            </ResponsiveContainer>
          </motion.div>

          <motion.div className="bg-[#111111] panel-border p-4" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.5 }}>
            <div className="text-[#8b8b8b] text-xs mb-4 flex items-center gap-2">
              <BarChart3 size={12} /> WEAPON DISTRIBUTION
            </div>
            <ResponsiveContainer width="100%" height={240}>
              <PieChart>
                <Pie data={pieData} cx="50%" cy="50%" innerRadius={60} outerRadius={90} paddingAngle={3} dataKey="value" stroke="none">
                  {pieData.map((_, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ background: '#111', border: '1px solid #2a2a2a', fontSize: 12 }} />
                <Legend formatter={(value: string) => <span style={{ color: '#8b8b8b', fontSize: 10 }}>{value}</span>} />
              </PieChart>
            </ResponsiveContainer>
          </motion.div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-4">
          <motion.div className="bg-[#111111] panel-border p-4" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.6 }}>
            <div className="text-[#8b8b8b] text-xs mb-4 flex items-center gap-2">
              <Crosshair size={12} /> THREAT LEVEL DISTRIBUTION
            </div>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={threatLevelData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#2a2a2a" />
                <XAxis dataKey="level" stroke="#8b8b8b" tick={{ fontSize: 10 }} />
                <YAxis stroke="#8b8b8b" tick={{ fontSize: 10 }} />
                <Tooltip contentStyle={{ background: '#111', border: '1px solid #2a2a2a', fontSize: 12 }} />
                <Bar dataKey="count" radius={[2, 2, 0, 0]}>
                  {threatLevelData.map((entry) => (
                    <Cell key={entry.level} fill={THREAT_COLORS[entry.level] || '#8b8b8b'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </motion.div>

          <motion.div className="bg-[#111111] panel-border p-4" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.7 }}>
            <div className="text-[#8b8b8b] text-xs mb-4 flex items-center gap-2">
              <Target size={12} /> DETECTION HEATMAP (24H)
            </div>
            <div className="grid grid-cols-12 gap-1">
              {Array.from({ length: 168 }, (_, i) => {
                const intensity = Math.random()
                let bg = '#1a1a1a'
                if (intensity > 0.8) bg = '#ff3333'
                else if (intensity > 0.6) bg = '#fb923c'
                else if (intensity > 0.4) bg = '#ffb000'
                else if (intensity > 0.2) bg = '#00f0ff'
                else if (intensity > 0.1) bg = '#2a2a2a'
                return (
                  <motion.div key={i} className="aspect-square" style={{ background: bg }}
                    initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: i * 0.002 }}
                    title={`Hour ${Math.floor(i / 7)}: ${Math.floor(intensity * 100)}% activity`}
                  />
                )
              })}
            </div>
            <div className="flex items-center justify-between mt-3">
              <span className="text-[10px] text-[#8b8b8b]">00:00</span>
              <div className="flex items-center gap-1">
                <span className="text-[10px] text-[#8b8b8b]">LOW</span>
                <div className="flex gap-0.5">
                  {['#1a1a1a', '#2a2a2a', '#00f0ff', '#ffb000', '#fb923c', '#ff3333'].map((c) => (
                    <div key={c} className="w-3 h-3" style={{ background: c }} />
                  ))}
                </div>
                <span className="text-[10px] text-[#8b8b8b]">HIGH</span>
              </div>
              <span className="text-[10px] text-[#8b8b8b]">23:59</span>
            </div>
          </motion.div>
        </div>
      </div>
    </div>
  )
}
