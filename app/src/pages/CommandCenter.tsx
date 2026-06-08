import { useState, useEffect, useRef, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  AlertTriangle, Shield, Target, Cpu, Users,
  Radio, Crosshair, Scan
} from 'lucide-react'

interface Detection {
  id: number
  class: string
  confidence: number
  bbox: number[]
  threat_level: string
  threat_score: number
  weapon_type: string
}

interface StreamFrame {
  type: string
  timestamp: string
  image: string
  detections: Detection[]
  camera_id: string
  frame_num: number
}

const THREAT_COLORS: Record<string, string> = {
  LOW: '#4ade80',
  MEDIUM: '#facc15',
  HIGH: '#fb923c',
  CRITICAL: '#ff3333',
}

export default function CommandCenter() {
  const [connected, setConnected] = useState(false)
  const [currentFrame, setCurrentFrame] = useState<StreamFrame | null>(null)
  const [threatLevel, setThreatLevel] = useState('LOW')
  const [logs, setLogs] = useState<string[]>([])
  const [systemStats, setSystemStats] = useState({ cpu: 42, memory: 58, network: 12, fps: 20 })
  const [scanActive, setScanActive] = useState(false)
  const [selectedCamera, setSelectedCamera] = useState('CAM-001')
  const wsRef = useRef<WebSocket | null>(null)
  const logEndRef = useRef<HTMLDivElement>(null)
  const reconnectTimeout = useRef<ReturnType<typeof setTimeout> | null>(null)

  const cameras = [
    { id: 'CAM-001', name: 'Lobby Main Entrance' },
    { id: 'CAM-002', name: 'Parking Garage L1' },
    { id: 'CAM-003', name: 'Elevator Bank A' },
    { id: 'CAM-004', name: 'Server Room Corridor' },
    { id: 'CAM-005', name: 'Rooftop Access' },
  ]

  const connectWebSocket = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return

    const wsUrl = `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/video`
    const ws = new WebSocket(wsUrl)

    ws.onopen = () => {
      setConnected(true)
      ws.send(JSON.stringify({ source: 'demo', camera_id: selectedCamera }))
    }

    ws.onmessage = (event) => {
      try {
        const data: StreamFrame = JSON.parse(event.data)
        if (data.type === 'frame') {
          setCurrentFrame(data)
          const maxThreat = data.detections.reduce(
            (max, d) => (d.threat_score > max.threat_score ? d : max),
            data.detections[0] || { threat_level: 'LOW' }
          )
          setThreatLevel(maxThreat?.threat_level || 'LOW')

          data.detections.forEach((det) => {
            const logEntry = `[${new Date().toLocaleTimeString('en-US', { hour12: false })}] >> ${det.class.toUpperCase()}_DETECTED (ID: #${det.id}) CONF: ${(det.confidence * 100).toFixed(0)}% THREAT: ${det.threat_level}`
            setLogs((prev) => [...prev.slice(-49), logEntry])
          })

          setSystemStats((prev) => ({
            cpu: Math.min(85, Math.max(15, prev.cpu + (Math.random() - 0.5) * 8)),
            memory: Math.min(90, Math.max(30, prev.memory + (Math.random() - 0.5) * 4)),
            network: Math.min(50, Math.max(5, prev.network + (Math.random() - 0.5) * 6)),
            fps: 18 + Math.floor(Math.random() * 4),
          }))
        }
      } catch (e) {
        console.error('WebSocket message parse error:', e)
      }
    }

    ws.onclose = () => {
      setConnected(false)
      reconnectTimeout.current = setTimeout(connectWebSocket, 3000)
    }

    ws.onerror = () => {
      ws.close()
    }

    wsRef.current = ws
  }, [selectedCamera])

  useEffect(() => {
    connectWebSocket()
    return () => {
      if (reconnectTimeout.current) clearTimeout(reconnectTimeout.current)
      wsRef.current?.close()
    }
  }, [connectWebSocket])

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [logs])

  const handleCameraSwitch = (camId: string) => {
    setSelectedCamera(camId)
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ source: 'demo', camera_id: camId }))
    }
  }

  const triggerScan = () => {
    setScanActive(true)
    setTimeout(() => setScanActive(false), 2000)
  }

  return (
    <div className="pt-16 min-h-screen bg-[#050505]">
      <div className="p-4 grid grid-cols-1 lg:grid-cols-4 gap-4 h-[calc(100vh-64px)]">
        <div className="lg:col-span-1 space-y-4 overflow-y-auto">
          <div className="bg-[#111111] panel-border p-4">
            <div className="text-[#8b8b8b] text-xs mb-2 flex items-center gap-2">
              <AlertTriangle size={12} />
              CURRENT THREAT LEVEL
            </div>
            <motion.div
              className="font-display text-4xl tracking-wider text-center py-3"
              style={{ color: THREAT_COLORS[threatLevel] }}
              animate={threatLevel === 'CRITICAL' ? { opacity: [1, 0.4, 1] } : {}}
              transition={{ duration: 1, repeat: threatLevel === 'CRITICAL' ? Infinity : 0 }}
            >
              {threatLevel}
            </motion.div>
            <div className="flex justify-between text-xs text-[#8b8b8b] mt-2">
              <span>Active Targets</span>
              <span className="text-[#fbfbfb]">{currentFrame?.detections.length || 0}</span>
            </div>
          </div>

          <div className="bg-[#111111] panel-border p-4">
            <div className="text-[#8b8b8b] text-xs mb-3 flex items-center gap-2">
              <Crosshair size={12} />
              DETECTION BREAKDOWN
            </div>
            {['person', 'gun', 'knife'].map((cls) => {
              const count = currentFrame?.detections.filter((d) => d.class === cls).length || 0
              const maxVal = Math.max(currentFrame?.detections.length || 1, 1)
              return (
                <div key={cls} className="mb-2">
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-[#8b8b8b] uppercase">{cls}</span>
                    <span className="text-[#fbfbfb]">{count}</span>
                  </div>
                  <div className="h-4 bg-[#1a1a1a]">
                    <motion.div
                      className="h-full bg-[#ffb000]"
                      initial={{ width: 0 }}
                      animate={{ width: `${(count / maxVal) * 100}%` }}
                      transition={{ duration: 0.3 }}
                    />
                  </div>
                </div>
              )
            })}
          </div>

          <div className="bg-[#111111] panel-border p-4 flex-1">
            <div className="text-[#8b8b8b] text-xs mb-2 flex items-center gap-2">
              <Scan size={12} />
              DETECTION LOG
            </div>
            <div className="h-48 overflow-y-auto text-xs space-y-1 font-mono-data">
              <AnimatePresence>
                {logs.map((log, i) => (
                  <motion.div
                    key={`${i}-${log}`}
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    className="text-[#8b8b8b] hover:text-[#fbfbfb] transition-colors truncate"
                  >
                    {log}
                  </motion.div>
                ))}
              </AnimatePresence>
              <div ref={logEndRef} />
            </div>
          </div>
        </div>

        <div className="lg:col-span-2 flex flex-col gap-4">
          <div className="bg-[#111111] panel-border p-2 flex items-center gap-2 overflow-x-auto">
            {cameras.map((cam) => (
              <button
                key={cam.id}
                onClick={() => handleCameraSwitch(cam.id)}
                className={`px-3 py-1.5 text-xs whitespace-nowrap transition-colors ${
                  selectedCamera === cam.id
                    ? 'bg-[#ffb000] text-[#050505]'
                    : 'bg-[#1a1a1a] text-[#8b8b8b] hover:text-[#fbfbfb]'
                }`}
              >
                <Radio size={10} className="inline mr-1" />
                {cam.id}
              </button>
            ))}
            <div className="ml-auto flex items-center gap-2 text-xs">
              <span className="text-[#8b8b8b]">STATUS:</span>
              <span className={connected ? 'text-green-400' : 'text-red-400'}>
                {connected ? 'CONNECTED' : 'OFFLINE'}
              </span>
            </div>
          </div>

          <div
            className={`relative flex-1 bg-[#000] crt-overlay crosshair ${scanActive ? 'scan-active' : ''}`}
          >
            {currentFrame?.image ? (
              <img
                src={`data:image/jpeg;base64,${currentFrame.image}`}
                alt="CCTV Feed"
                className="w-full h-full object-cover"
              />
            ) : (
              <div className="w-full h-full flex items-center justify-center">
                <div className="text-center">
                  <Shield size={48} className="mx-auto text-[#2a2a2a] mb-4" />
                  <div className="text-[#8b8b8b] text-sm">AWAITING VIDEO FEED</div>
                  <div className="text-[#8b8b8b] text-xs mt-1">Establishing connection to {selectedCamera}...</div>
                </div>
              </div>
            )}

            <div className="scan-line" />

            {currentFrame?.detections.map((det) => (
              <DetectionOverlay key={det.id} detection={det} />
            ))}

            <div className="absolute bottom-4 right-4 z-20 flex gap-2">
              <button
                onClick={triggerScan}
                className="bg-[#111111] border border-[#2a2a2a] text-[#ffb000] px-3 py-1.5 text-xs hover:bg-[#1a1a1a] transition-colors flex items-center gap-1.5"
              >
                <Scan size={12} />
                SCAN
              </button>
              <button
                className="bg-[#111111] border border-[#2a2a2a] text-[#8b8b8b] px-3 py-1.5 text-xs hover:text-[#fbfbfb] transition-colors flex items-center gap-1.5"
              >
                <Target size={12} />
                LOCK
              </button>
            </div>
          </div>
        </div>

        <div className="lg:col-span-1 space-y-4 overflow-y-auto">
          <div className="bg-[#111111] panel-border p-4">
            <div className="text-[#8b8b8b] text-xs mb-3 flex items-center gap-2">
              <ActivityIcon />
              DETECTION ACTIVITY
            </div>
            <div className="flex items-end gap-1 h-16">
              {Array.from({ length: 24 }, (_, i) => {
                const h = Math.random() * 100
                return (
                  <motion.div
                    key={i}
                    className="flex-1 bg-[#00f0ff]"
                    initial={{ height: 0 }}
                    animate={{ height: `${h}%`, opacity: h > 70 ? 1 : 0.4 }}
                    transition={{ duration: 0.5, delay: i * 0.02 }}
                  />
                )
              })}
            </div>
            <div className="flex justify-between text-[10px] text-[#8b8b8b] mt-1">
              <span>00:00</span>
              <span>12:00</span>
              <span>23:59</span>
            </div>
          </div>

          <div className="bg-[#111111] panel-border p-4">
            <div className="text-[#8b8b8b] text-xs mb-3 flex items-center gap-2">
              <Users size={12} />
              TARGET PROFILE
            </div>
            {currentFrame?.detections[0] ? (
              <div>
                <div className="aspect-square bg-[#1a1a1a] border border-[#2a2a2a] mb-3 flex items-center justify-center relative overflow-hidden">
                  <Target size={32} className="text-[#ffb000] opacity-50" />
                  <div className="absolute top-2 left-2 text-[10px] text-[#8b8b8b]">
                    #{currentFrame.detections[0].id}
                  </div>
                </div>
                <div className="space-y-1 text-xs">
                  <div className="flex justify-between">
                    <span className="text-[#8b8b8b]">CLASS</span>
                    <span className="text-[#fbfbfb] uppercase">{currentFrame.detections[0].class}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#8b8b8b]">CONFIDENCE</span>
                    <span className="text-[#ffb000]">{(currentFrame.detections[0].confidence * 100).toFixed(0)}%</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#8b8b8b]">THREAT</span>
                    <span style={{ color: THREAT_COLORS[currentFrame.detections[0].threat_level] }}>
                      {currentFrame.detections[0].threat_level}
                    </span>
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-[#8b8b8b] text-xs text-center py-6">NO ACTIVE TARGET</div>
            )}
          </div>

          <div className="bg-[#111111] panel-border p-4">
            <div className="text-[#8b8b8b] text-xs mb-3 flex items-center gap-2">
              <Cpu size={12} />
              SYSTEM STATUS
            </div>
            <div className="space-y-3">
              <Gauge label="CPU" value={systemStats.cpu} unit="%" />
              <Gauge label="MEMORY" value={systemStats.memory} unit="%" />
              <Gauge label="NETWORK" value={systemStats.network} unit="ms" />
              <Gauge label="FPS" value={systemStats.fps} unit="fps" />
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

function DetectionOverlay({ detection }: { detection: Detection }) {
  const [x1, y1, x2, y2] = detection.bbox
  const w = x2 - x1
  const h = y2 - y1

  return (
    <motion.div
      className="absolute pointer-events-none"
      style={{
        left: `${(x1 / 640) * 100}%`,
        top: `${(y1 / 480) * 100}%`,
        width: `${(w / 640) * 100}%`,
        height: `${(h / 480) * 100}%`,
        border: `2px solid ${THREAT_COLORS[detection.threat_level]}`,
        background: `${THREAT_COLORS[detection.threat_level]}10`,
      }}
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.2 }}
    >
      <div
        className="absolute -top-5 left-0 px-1.5 py-0.5 text-[10px] whitespace-nowrap font-mono-data"
        style={{
          background: THREAT_COLORS[detection.threat_level],
          color: '#000',
        }}
      >
        {detection.class.toUpperCase()} #{detection.id} {(detection.confidence * 100).toFixed(0)}%
      </div>
    </motion.div>
  )
}

function Gauge({ label, value, unit }: { label: string; value: number; unit: string }) {
  return (
    <div>
      <div className="flex justify-between text-[10px] mb-1">
        <span className="text-[#8b8b8b]">{label}</span>
        <span className="text-[#fbfbfb]">{Math.round(value)}{unit}</span>
      </div>
      <div className="h-1.5 bg-[#1a1a1a] overflow-hidden">
        <motion.div
          className="h-full bg-[#ffb000]"
          animate={{ width: `${Math.min(value, 100)}%` }}
          transition={{ duration: 0.5 }}
        />
      </div>
    </div>
  )
}

function ActivityIcon() {
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
    </svg>
  )
}
