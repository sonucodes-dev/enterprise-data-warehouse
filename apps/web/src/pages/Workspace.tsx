
import Architecture from './workspace/Architecture'
import Pipelines from './workspace/Pipelines'
import DataQuality from './workspace/DataQuality'
import Performance from './workspace/Performance'
import HistoricalReplay from './workspace/HistoricalReplay'
import Documentation from './workspace/Documentation'
import '../styles/engineering.css'


import DataExplorer from './workspace/DataExplorer'
import { lazy, Suspense } from 'react'
import '../styles/developer.css'

const SQLWorkspace = lazy(
  () => import('./workspace/SQLWorkspace')
)

import '../styles/analytics.css'
import BusinessDashboard from './workspace/BusinessDashboard'
import { useEffect, useState } from 'react'

import {
  Routes,
  Route,
  Navigate,
  useLocation,
} from 'react-router-dom'

import {
  Menu,
  Search,
  ChevronRight,
  PanelLeft,
} from 'lucide-react'

import WorkspaceSidebar
  from '../components/layout/WorkspaceSidebar'

import CommandPalette
  from '../components/layout/CommandPalette'

import ThemeToggle from '../components/ui/ThemeToggle'

import Overview from './workspace/Overview'
import Analytics from './workspace/Analytics'
import ModulePreview from './workspace/ModulePreview'

import { allNavigation } from '../lib/navigation'

import '../styles/workspace.css'

function readSidebarPreference() {
  try {
    return localStorage.getItem(
      'nexusdw-sidebar-collapsed'
    ) === 'true'
  } catch {
    return false
  }
}

export default function Workspace() {
  const [collapsed, setCollapsed] = useState(
    readSidebarPreference
  )

  const [mobileOpen, setMobileOpen] = useState(false)
  const [commandOpen, setCommandOpen] = useState(false)

  const { pathname } = useLocation()

  const title = allNavigation.find(
    item => item.path === pathname
  )?.label ?? 'Overview'

  function toggleSidebar() {
    setCollapsed(value => !value)
  }

  useEffect(() => {
    try {
      localStorage.setItem(
        'nexusdw-sidebar-collapsed',
        String(collapsed)
      )
    } catch {
      // Sidebar remains usable without storage.
    }
  }, [collapsed])

  useEffect(() => {
    function shortcuts(event: KeyboardEvent) {
      const target = event.target as HTMLElement | null

      const editing = target && (
        ['INPUT', 'TEXTAREA', 'SELECT']
          .includes(target.tagName) ||
        target.isContentEditable
      )

      if (
        (event.ctrlKey || event.metaKey) &&
        event.key.toLowerCase() === 'k'
      ) {
        event.preventDefault()
        setCommandOpen(value => !value)
      }

      if (
        !editing &&
        (event.ctrlKey || event.metaKey) &&
        event.key.toLowerCase() === 'b'
      ) {
        event.preventDefault()
        setCollapsed(value => !value)
      }

      if (event.key === 'Escape') {
        setMobileOpen(false)
        setCommandOpen(false)
      }
    }

    window.addEventListener('keydown', shortcuts)

    return () => {
      window.removeEventListener(
        'keydown',
        shortcuts
      )
    }
  }, [])

  return (
    <div
      className={
        'workspace-shell ' +
        (collapsed ? 'sidebar-is-collapsed' : '')
      }
    >
      {mobileOpen && (
        <button
          className="mobile-sidebar-overlay"
          onClick={() => setMobileOpen(false)}
          aria-label="Close sidebar"
        />
      )}

      <WorkspaceSidebar
        collapsed={collapsed}
        mobileOpen={mobileOpen}
        onToggle={toggleSidebar}
        onSearch={() => setCommandOpen(true)}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="workspace-body">
        <header className="workspace-topbar">

          <div className="workspace-breadcrumb">
            <button
              className="workspace-mobile-menu"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={21} />
            </button>

            <button
              className="workspace-desktop-toggle"
              onClick={toggleSidebar}
              aria-label="Toggle sidebar"
            >
              <PanelLeft size={17} />
            </button>

            <span>Workspace</span>
            <ChevronRight size={13} />
            <strong>{title}</strong>
          </div>

          <div className="workspace-topbar-actions">
            <button
              className="workspace-global-search"
              onClick={() => setCommandOpen(true)}
              aria-label="Search workspace"
            >
              <Search size={16} />
              <span>Search</span>
              <kbd>Ctrl K</kbd>
            </button>

            <ThemeToggle />
          </div>
        </header>

        <main className="workspace-main">
          <Routes>
            <Route index element={<Overview />} />

            <Route
              path="analytics"
              element={<Analytics />}
            />

            {allNavigation
              .filter(item =>
                ![
                  '/workspace',
                  '/workspace/analytics',
                ].includes(item.path)
              )
              .map(item => (
                <Route
                  key={item.path}
                  path={item.path.replace('/workspace/', '')}
                  element={
                    ['sales', 'inventory', 'logistics',
                     'finance', 'procurement'].includes(
                      item.path.replace('/workspace/', '')
                    )
                      ? <BusinessDashboard
                          key={item.path}
                          domain={item.path.replace('/workspace/', '')}
                        />
                      : item.path === '/workspace/explorer'
                        ? <DataExplorer />
                        : item.path === '/workspace/sql'
                          ? <Suspense fallback={
                              <div className="workspace-data-state">
                                Loading SQL workspace...
                              </div>
                            }>
                              <SQLWorkspace />
                            </Suspense>
                          : item.path === '/workspace/architecture'
                            ? <Architecture />
                            : item.path === '/workspace/pipelines'
                              ? <Pipelines />
                              : item.path === '/workspace/quality'
                                ? <DataQuality />
                                : item.path === '/workspace/performance'
                                  ? <Performance />
                                  : item.path === '/workspace/replay'
                                    ? <HistoricalReplay />
                                    : item.path === '/workspace/docs'
                                      ? <Documentation />
                                      : <ModulePreview />
                  }
                />
              ))}

            <Route
              path="*"
              element={
                <Navigate to="/workspace" replace />
              }
            />
          </Routes>
        </main>
      </div>

      <CommandPalette
        open={commandOpen}
        onClose={() => setCommandOpen(false)}
      />
    </div>
  )
}
