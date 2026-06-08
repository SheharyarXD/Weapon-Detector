import { motion } from 'framer-motion'

export function LoadingScreen() {
  return (
    <div className="min-h-screen bg-[#050505] flex items-center justify-center">
      <motion.div
        className="text-center"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ duration: 0.5 }}
      >
        <div className="font-display text-3xl tracking-wider text-[#ffb000] glow-amber mb-4">
          SENTINEL_AI
        </div>
        <div className="text-[#8b8b8b] text-sm">
          INITIALIZING SYSTEM...
        </div>
        <motion.div
          className="mt-6 w-48 h-[2px] bg-[#1a1a1a] mx-auto overflow-hidden"
        >
          <motion.div
            className="h-full bg-[#ffb000]"
            initial={{ width: '0%' }}
            animate={{ width: '100%' }}
            transition={{ duration: 1.5, ease: 'easeInOut' }}
          />
        </motion.div>
      </motion.div>
    </div>
  )
}
