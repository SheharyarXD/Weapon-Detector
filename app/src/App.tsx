import { Routes, Route } from 'react-router'
import { lazy, Suspense } from 'react'
import { Header } from './components/Header'
import { LoadingScreen } from './components/LoadingScreen'

const CommandCenter = lazy(() => import('./pages/CommandCenter'))
const Dashboard = lazy(() => import('./pages/Dashboard'))
const Analytics = lazy(() => import('./pages/Analytics'))
const Incidents = lazy(() => import('./pages/Incidents'))
const Datasets = lazy(() => import('./pages/Datasets'))
const Settings = lazy(() => import('./pages/Settings'))

function App() {
  return (
    <div className="min-h-screen bg-[#050505] text-[#fbfbfb] font-mono-data">
      <Header />
      <Suspense fallback={<LoadingScreen />}>
        <Routes>
          <Route path="/" element={<CommandCenter />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/incidents" element={<Incidents />} />
          <Route path="/datasets" element={<Datasets />} />
          <Route path="/settings" element={<Settings />} />
        </Routes>
      </Suspense>
    </div>
  )
}

export default App
