import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Download, Trash2, Filter, ChevronLeft, ChevronRight } from 'lucide-react'

interface Incident {
  id: number
  timestamp: string
  weapon_type: string
  threat_level: string
  threat_score: number
  person_id: number | null
  camera_id: string
  confidence: number
}

const THREAT_COLORS: Record<string, string> = {
  LOW: '#4ade80',
  MEDIUM: '#facc15',
  HIGH: '#fb923c',
  CRITICAL: '#ff3333',
}

export default function Incidents() {
  const [incidents, setIncidents] = useState<Incident[]>([])
  const [filtered, setFiltered] = useState<Incident[]>([])
  const [page, setPage] = useState(0)
  const [filterLevel, setFilterLevel] = useState('ALL')
  const [selectedIncident, setSelectedIncident] = useState<Incident | null>(null)
  const pageSize = 10

  useEffect(() => {
    loadIncidents()
    const interval = setInterval(loadIncidents, 10000)
    return () => clearInterval(interval)
  }, [])

  useEffect(() => {
    let data = [...incidents]
    if (filterLevel !== 'ALL') {
      data = data.filter((i) => i.threat_level === filterLevel)
    }
    setFiltered(data)
    setPage(0)
  }, [incidents, filterLevel])

  const loadIncidents = async () => {
    try {
      const res = await fetch('/api/incidents?limit=500')
      if (res.ok) {
        const data = await res.json()
        setIncidents(data.incidents || [])
      }
    } catch (e) {
      console.error('Failed to load incidents:', e)
    }
  }

  const exportCSV = async () => {
    try {
      const res = await fetch('/api/incidents/export/csv')
      if (res.ok) {
        const blob = await res.blob()
        const url = window.URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = `sentinel_incidents_${new Date().toISOString().slice(0, 10)}.csv`
        a.click()
        window.URL.revokeObjectURL(url)
      }
    } catch (e) {
      console.error('Export failed:', e)
    }
  }

  const deleteIncident = async (id: number) => {
    try {
      await fetch(`/api/incidents/${id}`, { method: 'DELETE' })
      setIncidents((prev) => prev.filter((i) => i.id !== id))
    } catch (e) {
      console.error('Delete failed:', e)
    }
  }

  const totalPages = Math.ceil(filtered.length / pageSize)
  const pagedData = filtered.slice(page * pageSize, (page + 1) * pageSize)

  return (
    <div className="pt-16 min-h-screen bg-[#050505]">
      <div className="p-6 max-w-7xl mx-auto">
        <div className="mb-6 flex items-center justify-between flex-wrap gap-4">
          <div>
            <h1 className="font-display text-2xl tracking-wider text-[#fbfbfb]">
              INCIDENTS <span className="text-[#8b8b8b] text-sm">// REPORTS</span>
            </h1>
            <p className="text-[#8b8b8b] text-xs mt-1">{filtered.length} total incident records</p>
          </div>
          <div className="flex items-center gap-2">
            <button onClick={exportCSV}
              className="bg-[#1a1a1a] border border-[#2a2a2a] text-[#8b8b8b] hover:text-[#fbfbfb] px-4 py-2 text-xs transition-colors flex items-center gap-2">
              <Download size={12} /> EXPORT CSV
            </button>
          </div>
        </div>

        <div className="bg-[#111111] panel-border p-3 mb-4 flex items-center gap-2 flex-wrap">
          <Filter size={12} className="text-[#8b8b8b]" />
          {['ALL', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'].map((level) => (
            <button key={level} onClick={() => setFilterLevel(level)}
              className={`px-3 py-1 text-[10px] tracking-wider transition-colors ${
                filterLevel === level
                  ? level === 'ALL' ? 'bg-[#ffb000] text-[#050505]' : ''
                  : 'bg-[#1a1a1a] text-[#8b8b8b] hover:text-[#fbfbfb]'
              }`}
              style={filterLevel === level && level !== 'ALL' ? { backgroundColor: THREAT_COLORS[level], color: '#000' } : {}}>
              {level}
            </button>
          ))}
        </div>

        <div className="bg-[#111111] panel-border overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-[#2a2a2a]">
                  <th className="text-left text-[10px] text-[#8b8b8b] px-4 py-3 tracking-wider">ID</th>
                  <th className="text-left text-[10px] text-[#8b8b8b] px-4 py-3 tracking-wider">TIMESTAMP</th>
                  <th className="text-left text-[10px] text-[#8b8b8b] px-4 py-3 tracking-wider">WEAPON</th>
                  <th className="text-left text-[10px] text-[#8b8b8b] px-4 py-3 tracking-wider">THREAT</th>
                  <th className="text-left text-[10px] text-[#8b8b8b] px-4 py-3 tracking-wider">SCORE</th>
                  <th className="text-left text-[10px] text-[#8b8b8b] px-4 py-3 tracking-wider">PERSON ID</th>
                  <th className="text-left text-[10px] text-[#8b8b8b] px-4 py-3 tracking-wider">CAMERA</th>
                  <th className="text-left text-[10px] text-[#8b8b8b] px-4 py-3 tracking-wider">CONF</th>
                  <th className="text-left text-[10px] text-[#8b8b8b] px-4 py-3 tracking-wider"></th>
                </tr>
              </thead>
              <tbody>
                <AnimatePresence>
                  {pagedData.map((incident, i) => (
                    <motion.tr key={incident.id}
                      className="border-b border-[#1a1a1a] hover:bg-[#1a1a1a] cursor-pointer transition-colors"
                      initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.03 }}
                      onClick={() => setSelectedIncident(incident)}
                    >
                      <td className="px-4 py-3 text-xs text-[#8b8b8b]">#{incident.id}</td>
                      <td className="px-4 py-3 text-xs text-[#fbfbfb] font-mono-data">
                        {new Date(incident.timestamp).toLocaleString()}
                      </td>
                      <td className="px-4 py-3 text-xs text-[#fbfbfb] uppercase">{incident.weapon_type}</td>
                      <td className="px-4 py-3">
                        <span className="text-[10px] px-2 py-0.5 font-mono-data"
                          style={{ color: THREAT_COLORS[incident.threat_level], background: `${THREAT_COLORS[incident.threat_level]}15` }}>
                          {incident.threat_level}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          <div className="w-16 h-1.5 bg-[#1a1a1a]">
                            <div className="h-full" style={{ width: `${incident.threat_score}%`, background: THREAT_COLORS[incident.threat_level] }} />
                          </div>
                          <span className="text-xs text-[#8b8b8b]">{incident.threat_score}</span>
                        </div>
                      </td>
                      <td className="px-4 py-3 text-xs text-[#8b8b8b]">{incident.person_id || '-'}</td>
                      <td className="px-4 py-3 text-xs text-[#8b8b8b]">{incident.camera_id}</td>
                      <td className="px-4 py-3 text-xs text-[#ffb000]">{(incident.confidence * 100).toFixed(0)}%</td>
                      <td className="px-4 py-3">
                        <button onClick={(e) => { e.stopPropagation(); deleteIncident(incident.id) }}
                          className="text-[#8b8b8b] hover:text-red-400 transition-colors">
                          <Trash2 size={12} />
                        </button>
                      </td>
                    </motion.tr>
                  ))}
                </AnimatePresence>
              </tbody>
            </table>
          </div>

          <div className="flex items-center justify-between px-4 py-3 border-t border-[#2a2a2a]">
            <span className="text-[10px] text-[#8b8b8b]">
              Showing {page * pageSize + 1}-{Math.min((page + 1) * pageSize, filtered.length)} of {filtered.length}
            </span>
            <div className="flex items-center gap-1">
              <button onClick={() => setPage((p) => Math.max(0, p - 1))} disabled={page === 0}
                className="p-1 text-[#8b8b8b] hover:text-[#fbfbfb] disabled:opacity-30 transition-colors">
                <ChevronLeft size={14} />
              </button>
              {Array.from({ length: Math.min(5, totalPages) }, (_, i) => (
                <button key={i} onClick={() => setPage(i)}
                  className={`w-6 h-6 text-[10px] transition-colors ${
                    page === i ? 'bg-[#ffb000] text-[#050505]' : 'text-[#8b8b8b] hover:text-[#fbfbfb]'
                  }`}>
                  {i + 1}
                </button>
              ))}
              <button onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))} disabled={page >= totalPages - 1}
                className="p-1 text-[#8b8b8b] hover:text-[#fbfbfb] disabled:opacity-30 transition-colors">
                <ChevronRight size={14} />
              </button>
            </div>
          </div>
        </div>

        <AnimatePresence>
          {selectedIncident && (
            <motion.div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4"
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
              onClick={() => setSelectedIncident(null)}>
              <motion.div className="bg-[#111111] panel-border p-6 max-w-md w-full"
                initial={{ scale: 0.9, y: 20 }} animate={{ scale: 1, y: 0 }} exit={{ scale: 0.9, y: 20 }}
                onClick={(e) => e.stopPropagation()}>
                <div className="flex items-center justify-between mb-4">
                  <h3 className="font-display text-lg tracking-wider">INCIDENT #{selectedIncident.id}</h3>
                  <button onClick={() => setSelectedIncident(null)} className="text-[#8b8b8b] hover:text-[#fbfbfb]">x</button>
                </div>
                <div className="space-y-3 text-xs">
                  <div className="flex justify-between">
                    <span className="text-[#8b8b8b]">Timestamp</span>
                    <span className="text-[#fbfbfb] font-mono-data">{new Date(selectedIncident.timestamp).toLocaleString()}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#8b8b8b]">Weapon Type</span>
                    <span className="text-[#fbfbfb] uppercase">{selectedIncident.weapon_type}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#8b8b8b]">Threat Level</span>
                    <span style={{ color: THREAT_COLORS[selectedIncident.threat_level] }} className="font-mono-data">{selectedIncident.threat_level}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#8b8b8b]">Threat Score</span>
                    <span className="text-[#ffb000]">{selectedIncident.threat_score}/100</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#8b8b8b]">Person ID</span>
                    <span className="text-[#fbfbfb]">#{selectedIncident.person_id || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#8b8b8b]">Camera</span>
                    <span className="text-[#fbfbfb]">{selectedIncident.camera_id}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#8b8b8b]">Confidence</span>
                    <span className="text-[#ffb000]">{(selectedIncident.confidence * 100).toFixed(1)}%</span>
                  </div>
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  )
}
