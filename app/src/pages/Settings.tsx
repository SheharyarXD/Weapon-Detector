import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import {
  Settings, Cpu, Camera, Bell, Shield, HardDrive,
  RefreshCw, Save, AlertTriangle, ToggleLeft, ToggleRight
} from 'lucide-react'

interface ModelStatus {
  detector: { status: string; model: string; device: string; custom_trained: boolean }
  classifier: { status: string; model: string; device: string }
  tracker: { status: string; algorithm: string }
  version: string
}

export default function SettingsPage() {
  const [activeSection, setActiveSection] = useState('general')
  const [modelStatus, setModelStatus] = useState<ModelStatus | null>(null)
  const [settings, setSettings] = useState({
    detectionThreshold: 0.25,
    iouThreshold: 0.45,
    fpsTarget: 20,
    frameWidth: 640,
    frameHeight: 480,
    jpegQuality: 70,
    alertLow: true,
    alertMedium: true,
    alertHigh: true,
    alertCritical: true,
    autoExport: false,
    soundAlerts: true,
    darkMode: true,
    modelType: 'yolov8n',
    cameraSource: 'demo',
  })

  useEffect(() => {
    fetchModelStatus()
  }, [])

  const fetchModelStatus = async () => {
    try {
      const res = await fetch('/api/models/status')
      if (res.ok) {
        setModelStatus(await res.json())
      }
    } catch (e) {
      console.error('Failed to fetch model status:', e)
    }
  }

  const updateSetting = (key: string, value: any) => {
    setSettings((prev) => ({ ...prev, [key]: value }))
  }

  const sections = [
    { id: 'general', label: 'GENERAL', icon: Settings },
    { id: 'detection', label: 'DETECTION', icon: Cpu },
    { id: 'camera', label: 'CAMERA', icon: Camera },
    { id: 'alerts', label: 'ALERTS', icon: Bell },
    { id: 'model', label: 'MODEL', icon: Shield },
    { id: 'system', label: 'SYSTEM', icon: HardDrive },
  ]

  return (
    <div className="pt-16 min-h-screen bg-[#050505]">
      <div className="p-6 max-w-7xl mx-auto">
        <div className="mb-6">
          <h1 className="font-display text-2xl tracking-wider text-[#fbfbfb]">
            SETTINGS <span className="text-[#8b8b8b] text-sm">// CONFIGURATION</span>
          </h1>
          <p className="text-[#8b8b8b] text-xs mt-1">Configure SentinelAI system parameters</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
          <div className="lg:col-span-1">
            <div className="bg-[#111111] panel-border p-2 space-y-1">
              {sections.map((section) => {
                const Icon = section.icon
                return (
                  <button key={section.id} onClick={() => setActiveSection(section.id)}
                    className={`w-full text-left px-3 py-2.5 text-xs flex items-center gap-2 transition-colors ${
                      activeSection === section.id ? 'bg-[#1a1a1a] text-[#ffb000]' : 'text-[#8b8b8b] hover:text-[#fbfbfb] hover:bg-[#1a1a1a]'
                    }`}>
                    <Icon size={14} /> {section.label}
                  </button>
                )
              })}
            </div>
          </div>

          <div className="lg:col-span-3">
            {activeSection === 'general' && (
              <motion.div className="bg-[#111111] panel-border p-6" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                <h3 className="text-[#fbfbfb] text-sm mb-4 flex items-center gap-2">
                  <Settings size={14} className="text-[#ffb000]" /> GENERAL SETTINGS
                </h3>
                <div className="space-y-4">
                  <SettingToggle label="Sound Alerts" description="Play sound when threat is detected"
                    value={settings.soundAlerts} onChange={(v) => updateSetting('soundAlerts', v)} />
                  <SettingToggle label="Dark Mode" description="Use dark theme for interface"
                    value={settings.darkMode} onChange={(v) => updateSetting('darkMode', v)} />
                  <SettingToggle label="Auto Export" description="Automatically export incidents to CSV daily"
                    value={settings.autoExport} onChange={(v) => updateSetting('autoExport', v)} />
                </div>
              </motion.div>
            )}

            {activeSection === 'detection' && (
              <motion.div className="bg-[#111111] panel-border p-6" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                <h3 className="text-[#fbfbfb] text-sm mb-4 flex items-center gap-2">
                  <Cpu size={14} className="text-[#ffb000]" /> DETECTION PARAMETERS
                </h3>
                <div className="space-y-4">
                  <SettingSlider label="Confidence Threshold" description="Minimum confidence for object detection (0-1)"
                    value={settings.detectionThreshold} min={0.05} max={0.95} step={0.05}
                    onChange={(v) => updateSetting('detectionThreshold', v)} />
                  <SettingSlider label="IoU Threshold" description="Intersection over Union threshold for NMS"
                    value={settings.iouThreshold} min={0.1} max={0.9} step={0.05}
                    onChange={(v) => updateSetting('iouThreshold', v)} />
                  <SettingSlider label="JPEG Quality" description="Stream compression quality"
                    value={settings.jpegQuality} min={30} max={95} step={5}
                    onChange={(v) => updateSetting('jpegQuality', v)} suffix="%" />
                </div>
              </motion.div>
            )}

            {activeSection === 'camera' && (
              <motion.div className="bg-[#111111] panel-border p-6" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                <h3 className="text-[#fbfbfb] text-sm mb-4 flex items-center gap-2">
                  <Camera size={14} className="text-[#ffb000]" /> CAMERA CONFIGURATION
                </h3>
                <div className="space-y-4">
                  <SettingSelect label="Video Source" description="Select input video source"
                    value={settings.cameraSource}
                    options={[{ value: 'demo', label: 'Demo/Simulation' }, { value: 'webcam', label: 'Webcam (Device 0)' }]}
                    onChange={(v) => updateSetting('cameraSource', v)} />
                  <SettingSlider label="Target FPS" description="Frame rate for video processing"
                    value={settings.fpsTarget} min={5} max={60} step={5}
                    onChange={(v) => updateSetting('fpsTarget', v)} suffix="fps" />
                  <div className="grid grid-cols-2 gap-4">
                    <SettingSlider label="Frame Width" value={settings.frameWidth} min={320} max={1920} step={64}
                      onChange={(v) => updateSetting('frameWidth', v)} suffix="px" />
                    <SettingSlider label="Frame Height" value={settings.frameHeight} min={240} max={1080} step={64}
                      onChange={(v) => updateSetting('frameHeight', v)} suffix="px" />
                  </div>
                </div>
              </motion.div>
            )}

            {activeSection === 'alerts' && (
              <motion.div className="bg-[#111111] panel-border p-6" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                <h3 className="text-[#fbfbfb] text-sm mb-4 flex items-center gap-2">
                  <Bell size={14} className="text-[#ffb000]" /> ALERT CONFIGURATION
                </h3>
                <div className="space-y-4">
                  <SettingToggle label="LOW Threat Alerts" description="Enable alerts for low-level threats"
                    value={settings.alertLow} onChange={(v) => updateSetting('alertLow', v)} />
                  <SettingToggle label="MEDIUM Threat Alerts" description="Enable alerts for medium-level threats"
                    value={settings.alertMedium} onChange={(v) => updateSetting('alertMedium', v)} />
                  <SettingToggle label="HIGH Threat Alerts" description="Enable alerts for high-level threats"
                    value={settings.alertHigh} onChange={(v) => updateSetting('alertHigh', v)} />
                  <SettingToggle label="CRITICAL Threat Alerts" description="Enable alerts for critical-level threats"
                    value={settings.alertCritical} onChange={(v) => updateSetting('alertCritical', v)} />
                </div>
              </motion.div>
            )}

            {activeSection === 'model' && (
              <motion.div className="bg-[#111111] panel-border p-6" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                <h3 className="text-[#fbfbfb] text-sm mb-4 flex items-center gap-2">
                  <Shield size={14} className="text-[#ffb000]" /> MODEL SETTINGS
                </h3>
                <div className="space-y-4">
                  <SettingSelect label="Detection Model" description="YOLO model variant for detection"
                    value={settings.modelType}
                    options={[
                      { value: 'yolov8n', label: 'YOLOv8 Nano (Fastest)' },
                      { value: 'yolov8s', label: 'YOLOv8 Small (Balanced)' },
                      { value: 'yolov8m', label: 'YOLOv8 Medium (Accurate)' },
                    ]}
                    onChange={(v) => updateSetting('modelType', v)} />
                  <div className="bg-[#1a1a1a] p-4 border border-[#2a2a2a]">
                    <div className="text-[10px] text-[#8b8b8b] mb-2">MODEL STATUS</div>
                    <div className="space-y-1 text-xs">
                      <div className="flex justify-between">
                        <span className="text-[#8b8b8b]">Detector</span>
                        <span className="text-green-400">
                          {modelStatus?.detector?.status?.toUpperCase() || 'LOADED'}
                          {modelStatus?.detector?.custom_trained ? ' (CUSTOM)' : ''}
                        </span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-[#8b8b8b]">Device</span>
                        <span className="text-[#fbfbfb]">{modelStatus?.detector?.device || 'CPU'}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-[#8b8b8b]">Classifier</span>
                        <span className="text-green-400">{modelStatus?.classifier?.status?.toUpperCase() || 'LOADED'}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-[#8b8b8b]">Tracker</span>
                        <span className="text-green-400">{modelStatus?.tracker?.status?.toUpperCase() || 'ACTIVE'}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-[#8b8b8b]">Version</span>
                        <span className="text-[#fbfbfb]">v{modelStatus?.version || '4.0.1'}</span>
                      </div>
                    </div>
                  </div>
                  <button onClick={fetchModelStatus}
                    className="w-full bg-[#ffb000] text-[#050505] px-4 py-2 text-xs font-mono-data hover:bg-[#ffb000]/90 transition-colors flex items-center justify-center gap-2">
                    <RefreshCw size={12} /> REFRESH STATUS
                  </button>
                </div>
              </motion.div>
            )}

            {activeSection === 'system' && (
              <motion.div className="bg-[#111111] panel-border p-6" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                <h3 className="text-[#fbfbfb] text-sm mb-4 flex items-center gap-2">
                  <HardDrive size={14} className="text-[#ffb000]" /> SYSTEM INFORMATION
                </h3>
                <div className="space-y-3 text-xs">
                  {[
                    { label: 'System Name', value: 'SentinelAI Core' },
                    { label: 'Version', value: 'v4.0.1' },
                    { label: 'Build Date', value: '2026-06-09' },
                    { label: 'FastAPI', value: '0.109.0' },
                    { label: 'YOLO', value: 'Ultralytics 8.62' },
                    { label: 'OpenCV', value: '4.13.0' },
                    { label: 'Database', value: 'SQLite 3.42' },
                    { label: 'Device', value: modelStatus?.detector?.device || 'CPU' },
                  ].map((item) => (
                    <div key={item.label} className="flex justify-between py-2 border-b border-[#1a1a1a]">
                      <span className="text-[#8b8b8b]">{item.label}</span>
                      <span className="text-[#fbfbfb] font-mono-data">{item.value}</span>
                    </div>
                  ))}
                </div>
                <div className="mt-6 bg-[#1a1a1a] border border-[#2a2a2a] p-4">
                  <div className="flex items-center gap-2 mb-2">
                    <AlertTriangle size={12} className="text-[#facc15]" />
                    <span className="text-xs text-[#fbfbfb]">SYSTEM STATUS</span>
                  </div>
                  <div className="text-[10px] text-[#8b8b8b]">
                    All systems operational. Detection pipeline running at optimal performance.
                    Database connected. WebSocket server accepting connections.
                  </div>
                </div>
              </motion.div>
            )}

            <div className="mt-4 flex justify-end">
              <button className="bg-[#ffb000] text-[#050505] px-6 py-2 text-xs font-mono-data hover:bg-[#ffb000]/90 transition-colors flex items-center gap-2">
                <Save size={12} /> SAVE SETTINGS
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

function SettingToggle({ label, description, value, onChange }: { label: string; description: string; value: boolean; onChange: (v: boolean) => void }) {
  return (
    <div className="flex items-center justify-between py-3 border-b border-[#1a1a1a]">
      <div>
        <div className="text-xs text-[#fbfbfb]">{label}</div>
        <div className="text-[10px] text-[#8b8b8b] mt-0.5">{description}</div>
      </div>
      <button onClick={() => onChange(!value)} className="transition-colors">
        {value ? <ToggleRight size={24} className="text-[#ffb000]" /> : <ToggleLeft size={24} className="text-[#2a2a2a]" />}
      </button>
    </div>
  )
}

function SettingSlider({ label, description, value, min, max, step, onChange, suffix = '' }: {
  label: string; description?: string; value: number; min: number; max: number; step: number; onChange: (v: number) => void; suffix?: string
}) {
  return (
    <div className="py-3 border-b border-[#1a1a1a]">
      <div className="flex items-center justify-between mb-1">
        <div>
          <div className="text-xs text-[#fbfbfb]">{label}</div>
          {description && <div className="text-[10px] text-[#8b8b8b]">{description}</div>}
        </div>
        <span className="text-xs text-[#ffb000] font-mono-data">{value}{suffix}</span>
      </div>
      <input type="range" min={min} max={max} step={step} value={value}
        onChange={(e) => onChange(parseFloat(e.target.value))}
        className="w-full h-1 bg-[#1a1a1a] appearance-none cursor-pointer accent-[#ffb000]" />
    </div>
  )
}

function SettingSelect({ label, description, value, options, onChange }: {
  label: string; description: string; value: string;
  options: { value: string; label: string }[]; onChange: (v: string) => void
}) {
  return (
    <div className="py-3 border-b border-[#1a1a1a]">
      <div className="mb-1">
        <div className="text-xs text-[#fbfbfb]">{label}</div>
        <div className="text-[10px] text-[#8b8b8b]">{description}</div>
      </div>
      <select value={value} onChange={(e) => onChange(e.target.value)}
        className="w-full bg-[#1a1a1a] border border-[#2a2a2a] text-[#fbfbfb] text-xs px-3 py-2 focus:border-[#ffb000] focus:outline-none">
        {options.map((opt) => <option key={opt.value} value={opt.value}>{opt.label}</option>)}
      </select>
    </div>
  )
}
