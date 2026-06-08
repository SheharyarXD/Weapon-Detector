import { useState, useRef, useCallback, useEffect } from 'react'
import { motion } from 'framer-motion'
import { Database, Upload, Download, Image, Plus, Save, Trash2, FileText, FolderOpen } from 'lucide-react'

interface BBox {
  id: number
  x: number
  y: number
  w: number
  h: number
  class_id: number
}

const CLASS_NAMES = ['handgun', 'rifle', 'knife', 'person']
const CLASS_COLORS = ['#ffb000', '#00f0ff', '#ff3333', '#4ade80']

interface DatasetInfo {
  name: string
  path: string
  images: number
  labels: number
}

export default function Datasets() {
  const [activeTab, setActiveTab] = useState<'images' | 'annotations' | 'export'>('images')
  const [uploadedImages, setUploadedImages] = useState<string[]>([])
  const [selectedImage, setSelectedImage] = useState<string | null>(null)
  const [bboxes, setBboxes] = useState<BBox[]>([])
  const [drawing, setDrawing] = useState(false)
  const [currentBox, setCurrentBox] = useState<{ x: number; y: number; w: number; h: number } | null>(null)
  const [selectedClass, setSelectedClass] = useState(0)
  const [datasets, setDatasets] = useState<DatasetInfo[]>([])
  const canvasRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    loadDatasets()
  }, [])

  const loadDatasets = async () => {
    try {
      const res = await fetch('/api/datasets/list')
      if (res.ok) {
        const data = await res.json()
        setDatasets(data.datasets || [])
      }
    } catch (e) {
      console.error('Failed to load datasets:', e)
    }
  }

  const handleImageUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files
    if (!files) return
    Array.from(files).forEach((file) => {
      const reader = new FileReader()
      reader.onload = (ev) => {
        const dataUrl = ev.target?.result as string
        setUploadedImages((prev) => [...prev, dataUrl])
        if (!selectedImage) setSelectedImage(dataUrl)
      }
      reader.readAsDataURL(file)
    })
  }

  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    if (!canvasRef.current) return
    const rect = canvasRef.current.getBoundingClientRect()
    const x = e.clientX - rect.left
    const y = e.clientY - rect.top
    setDrawing(true)
    setCurrentBox({ x, y, w: 0, h: 0 })
  }, [])

  const handleMouseMove = useCallback((e: React.MouseEvent) => {
    if (!drawing || !currentBox || !canvasRef.current) return
    const rect = canvasRef.current.getBoundingClientRect()
    const x = e.clientX - rect.left
    const y = e.clientY - rect.top
    setCurrentBox({ ...currentBox, w: x - currentBox.x, h: y - currentBox.y })
  }, [drawing, currentBox])

  const handleMouseUp = useCallback(() => {
    if (!currentBox) return
    const w = Math.abs(currentBox.w)
    const h = Math.abs(currentBox.h)
    if (w > 10 && h > 10) {
      setBboxes((prev) => [...prev, {
        id: Date.now(),
        x: currentBox.w < 0 ? currentBox.x + currentBox.w : currentBox.x,
        y: currentBox.h < 0 ? currentBox.y + currentBox.h : currentBox.y,
        w, h,
        class_id: selectedClass,
      }])
    }
    setDrawing(false)
    setCurrentBox(null)
  }, [currentBox, selectedClass])

  const deleteBox = (id: number) => {
    setBboxes((prev) => prev.filter((b) => b.id !== id))
  }

  const exportYOLO = () => {
    if (!canvasRef.current || bboxes.length === 0) return
    const rect = canvasRef.current.getBoundingClientRect()
    const imgW = rect.width
    const imgH = rect.height
    const lines = bboxes.map((b) => {
      const x_center = ((b.x + b.w / 2) / imgW).toFixed(6)
      const y_center = ((b.y + b.h / 2) / imgH).toFixed(6)
      const w = (b.w / imgW).toFixed(6)
      const h_norm = (b.h / imgH).toFixed(6)
      return `${b.class_id} ${x_center} ${y_center} ${w} ${h_norm}`
    })
    const blob = new Blob([lines.join('\n')], { type: 'text/plain' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'annotations.txt'
    a.click()
    URL.revokeObjectURL(url)
  }

  const tabs = [
    { id: 'images' as const, label: 'IMAGES', icon: Image },
    { id: 'annotations' as const, label: 'ANNOTATION TOOL', icon: Plus },
    { id: 'export' as const, label: 'EXPORT', icon: Download },
  ]

  return (
    <div className="pt-16 min-h-screen bg-[#050505]">
      <div className="p-6 max-w-7xl mx-auto">
        <div className="mb-6">
          <h1 className="font-display text-2xl tracking-wider text-[#fbfbfb]">
            DATASETS <span className="text-[#8b8b8b] text-sm">// MANAGER</span>
          </h1>
          <p className="text-[#8b8b8b] text-xs mt-1">Manage training datasets and annotate images</p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
          {datasets.length > 0 ? datasets.map((ds, i) => (
            <motion.div key={ds.name} className="bg-[#111111] panel-border p-4"
              initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.1 }}>
              <div className="flex items-center gap-2 mb-3">
                <Database size={14} className="text-[#ffb000]" />
                <span className="text-xs text-[#fbfbfb] font-mono-data">{ds.name}</span>
              </div>
              <div className="grid grid-cols-2 gap-2 text-[10px]">
                <div className="text-[#8b8b8b]">Images: <span className="text-[#fbfbfb]">{ds.images}</span></div>
                <div className="text-[#8b8b8b]">Labels: <span className="text-[#fbfbfb]">{ds.labels}</span></div>
              </div>
            </motion.div>
          )) : (
            <motion.div className="bg-[#111111] panel-border p-4 sm:col-span-3"
              initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
              <div className="flex items-center gap-2 text-[#8b8b8b] text-xs">
                <FolderOpen size={14} />
                <span>No datasets found. Upload images or use the dataset download script.</span>
              </div>
            </motion.div>
          )}
        </div>

        <div className="flex gap-1 mb-4 border-b border-[#2a2a2a]">
          {tabs.map((tab) => {
            const Icon = tab.icon
            return (
              <button key={tab.id} onClick={() => setActiveTab(tab.id)}
                className={`px-4 py-2 text-xs flex items-center gap-2 transition-colors border-b-2 ${
                  activeTab === tab.id ? 'text-[#ffb000] border-[#ffb000]' : 'text-[#8b8b8b] border-transparent hover:text-[#fbfbfb]'
                }`}>
                <Icon size={12} /> {tab.label}
              </button>
            )
          })}
        </div>

        {activeTab === 'images' && (
          <div>
            <div className="bg-[#111111] panel-border p-6 mb-4">
              <label className="flex flex-col items-center justify-center border-2 border-dashed border-[#2a2a2a] hover:border-[#ffb000] cursor-pointer transition-colors p-8">
                <Upload size={24} className="text-[#8b8b8b] mb-2" />
                <span className="text-xs text-[#8b8b8b]">Drag images here or click to upload</span>
                <span className="text-[10px] text-[#8b8b8b] mt-1">Supports: JPG, PNG, BMP</span>
                <input type="file" multiple accept="image/*" onChange={handleImageUpload} className="hidden" />
              </label>
            </div>
            {uploadedImages.length > 0 && (
              <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-6 gap-3">
                {uploadedImages.map((img, i) => (
                  <motion.div key={i}
                    className={`aspect-square bg-[#1a1a1a] border-2 cursor-pointer overflow-hidden ${selectedImage === img ? 'border-[#ffb000]' : 'border-[#2a2a2a]'}`}
                    initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: i * 0.05 }}
                    onClick={() => { setSelectedImage(img); setActiveTab('annotations') }}>
                    <img src={img} alt="" className="w-full h-full object-cover" />
                  </motion.div>
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === 'annotations' && (
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
            <div className="lg:col-span-3">
              {selectedImage ? (
                <div ref={canvasRef}
                  className="relative bg-[#000] border border-[#2a2a2a] cursor-crosshair overflow-hidden"
                  style={{ minHeight: '480px' }}
                  onMouseDown={handleMouseDown} onMouseMove={handleMouseMove}
                  onMouseUp={handleMouseUp} onMouseLeave={handleMouseUp}>
                  <img src={selectedImage} alt="Annotation target" className="w-full h-full object-contain" draggable={false} />
                  {bboxes.map((box) => (
                    <div key={box.id} className="absolute pointer-events-none"
                      style={{
                        left: box.x, top: box.y, width: box.w, height: box.h,
                        border: `2px solid ${CLASS_COLORS[box.class_id]}`,
                        background: `${CLASS_COLORS[box.class_id]}10`,
                      }}>
                      <div className="absolute -top-4 left-0 px-1 text-[9px] whitespace-nowrap"
                        style={{ background: CLASS_COLORS[box.class_id], color: '#000' }}>
                        {CLASS_NAMES[box.class_id]}
                      </div>
                    </div>
                  ))}
                  {currentBox && (
                    <div className="absolute pointer-events-none"
                      style={{
                        left: currentBox.w < 0 ? currentBox.x + currentBox.w : currentBox.x,
                        top: currentBox.h < 0 ? currentBox.y + currentBox.h : currentBox.y,
                        width: Math.abs(currentBox.w), height: Math.abs(currentBox.h),
                        border: `2px dashed ${CLASS_COLORS[selectedClass]}`,
                        background: `${CLASS_COLORS[selectedClass]}08`,
                      }} />
                  )}
                </div>
              ) : (
                <div className="bg-[#111111] panel-border p-12 flex flex-col items-center justify-center text-center">
                  <Image size={48} className="text-[#2a2a2a] mb-4" />
                  <p className="text-[#8b8b8b] text-sm">Select an image to annotate</p>
                  <button onClick={() => setActiveTab('images')} className="mt-4 text-[#ffb000] text-xs hover:underline">
                    Go to Images tab
                  </button>
                </div>
              )}
            </div>

            <div className="space-y-4">
              <div className="bg-[#111111] panel-border p-4">
                <div className="text-[#8b8b8b] text-[10px] mb-3 tracking-wider">CLASS</div>
                <div className="space-y-1">
                  {CLASS_NAMES.map((name, i) => (
                    <button key={name} onClick={() => setSelectedClass(i)}
                      className={`w-full text-left px-3 py-2 text-xs flex items-center gap-2 transition-colors ${selectedClass === i ? 'bg-[#1a1a1a]' : 'hover:bg-[#1a1a1a]'}`}>
                      <div className="w-3 h-3" style={{ background: CLASS_COLORS[i] }} />
                      <span className={selectedClass === i ? 'text-[#fbfbfb]' : 'text-[#8b8b8b]'}>{name.toUpperCase()}</span>
                    </button>
                  ))}
                </div>
              </div>

              <div className="bg-[#111111] panel-border p-4">
                <div className="text-[#8b8b8b] text-[10px] mb-3 tracking-wider">BOXES ({bboxes.length})</div>
                <div className="space-y-1 max-h-48 overflow-y-auto">
                  {bboxes.map((box) => (
                    <div key={box.id} className="flex items-center justify-between px-2 py-1 bg-[#1a1a1a]">
                      <span className="text-[10px] text-[#fbfbfb]">
                        <span style={{ color: CLASS_COLORS[box.class_id] }}>■</span> {CLASS_NAMES[box.class_id]} ({Math.round(box.w)}x{Math.round(box.h)})
                      </span>
                      <button onClick={() => deleteBox(box.id)} className="text-[#8b8b8b] hover:text-red-400 transition-colors">
                        <Trash2 size={10} />
                      </button>
                    </div>
                  ))}
                </div>
              </div>

              <button onClick={exportYOLO} disabled={bboxes.length === 0}
                className="w-full bg-[#ffb000] text-[#050505] px-4 py-2 text-xs font-mono-data hover:bg-[#ffb000]/90 transition-colors disabled:opacity-30 flex items-center justify-center gap-2">
                <Save size={12} /> EXPORT YOLO
              </button>
            </div>
          </div>
        )}

        {activeTab === 'export' && (
          <div className="bg-[#111111] panel-border p-6">
            <div className="text-[#8b8b8b] text-xs mb-4 flex items-center gap-2">
              <FileText size={12} /> EXPORT OPTIONS
            </div>
            <div className="space-y-3">
              {[
                { label: 'Export All Incidents (CSV)', desc: 'Download complete incident log as CSV', action: () => window.open('/api/incidents/export/csv', '_blank') },
                { label: 'Export Annotations (YOLO)', desc: 'Download bounding box annotations in YOLO format', action: () => setActiveTab('annotations') },
              ].map((opt) => (
                <div key={opt.label} className="flex items-center justify-between bg-[#1a1a1a] p-4">
                  <div>
                    <div className="text-xs text-[#fbfbfb]">{opt.label}</div>
                    <div className="text-[10px] text-[#8b8b8b] mt-0.5">{opt.desc}</div>
                  </div>
                  <button onClick={opt.action}
                    className="bg-[#1a1a1a] border border-[#2a2a2a] text-[#ffb000] hover:bg-[#ffb000] hover:text-[#050505] px-4 py-2 text-xs transition-colors flex items-center gap-2">
                    <Download size={12} /> EXPORT
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
