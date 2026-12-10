import { lazy, Suspense } from 'react'
import { useEffect } from 'react'
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  useLocation,
} from 'react-router-dom'

import LandingPage from './pages/LandingPage'


import './styles/landing.css'

function ScrollReset() {
  const { pathname } = useLocation()

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'instant' })
  }, [pathname])

  return null
}

const Workspace = lazy(
  () => import('./pages/Workspace')
)

export default function App() {
  return (
    <BrowserRouter>
      <ScrollReset />

      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/workspace/*" element={
          <Suspense fallback={
            <div style={{padding: '40px'}}>
              Loading workspace...
            </div>
          }>
            <Workspace />
          </Suspense>
        } />
        
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
