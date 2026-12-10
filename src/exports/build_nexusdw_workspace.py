from pathlib import Path
from datetime import datetime
import shutil

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "apps/web"
SRC = WEB / "src"

BACKUP = (
    ROOT / "data/processed/web_source_backups"
    / ("workspace_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
)

shutil.copytree(SRC, BACKUP)

def write(relative, content):
    path = SRC / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")
    print(f"CREATED: {relative}")

# ==================================================
# 1. WORKSPACE NAVIGATION
# ==================================================

write("lib/navigation.ts", """
import {
  LayoutDashboard,
  ChartNoAxesCombined,
  Database,
  Terminal,
  Layers,
  Workflow,
  ShieldCheck,
  Gauge,
  History,
  BookOpen,
  ShoppingCart,
  Warehouse,
  Truck,
  Wallet,
  Package,
} from 'lucide-react'

export const navigation = [
  {
    group: 'Workspace',
    items: [
      {
        label: 'Overview',
        path: '/workspace',
        icon: LayoutDashboard,
      },
      {
        label: 'Analytics',
        path: '/workspace/analytics',
        icon: ChartNoAxesCombined,
      },
      {
        label: 'Data explorer',
        path: '/workspace/explorer',
        icon: Database,
      },
      {
        label: 'SQL workspace',
        path: '/workspace/sql',
        icon: Terminal,
      },
    ],
  },
  {
    group: 'Business intelligence',
    items: [
      {
        label: 'Sales',
        path: '/workspace/sales',
        icon: ShoppingCart,
      },
      {
        label: 'Inventory',
        path: '/workspace/inventory',
        icon: Warehouse,
      },
      {
        label: 'Logistics',
        path: '/workspace/logistics',
        icon: Truck,
      },
      {
        label: 'Finance',
        path: '/workspace/finance',
        icon: Wallet,
      },
      {
        label: 'Procurement',
        path: '/workspace/procurement',
        icon: Package,
      },
    ],
  },
  {
    group: 'Engineering',
    items: [
      {
        label: 'Architecture',
        path: '/workspace/architecture',
        icon: Layers,
      },
      {
        label: 'Pipelines',
        path: '/workspace/pipelines',
        icon: Workflow,
      },
      {
        label: 'Data quality',
        path: '/workspace/quality',
        icon: ShieldCheck,
      },
      {
        label: 'Performance',
        path: '/workspace/performance',
        icon: Gauge,
      },
      {
        label: 'Historical replay',
        path: '/workspace/replay',
        icon: History,
      },
    ],
  },
  {
    group: 'Resources',
    items: [
      {
        label: 'Documentation',
        path: '/workspace/docs',
        icon: BookOpen,
      },
    ],
  },
]

export const allNavigation = navigation.flatMap(
  group => group.items
)
""")

# ==================================================
# 2. COMMAND PALETTE
# ==================================================

write("components/layout/CommandPalette.tsx", """
import {
  useEffect,
  useRef,
  useState,
} from 'react'

import {
  Search,
  ArrowRight,
  House,
} from 'lucide-react'

import { useNavigate } from 'react-router-dom'
import { allNavigation } from '../../lib/navigation'

interface Props {
  open: boolean
  onClose: () => void
}

export default function CommandPalette({
  open,
  onClose,
}: Props) {
  const [query, setQuery] = useState('')
  const [selected, setSelected] = useState(0)

  const inputRef = useRef<HTMLInputElement>(null)
  const navigate = useNavigate()

  const options = [
    ...allNavigation,
    {
      label: 'Landing page',
      path: '/',
      icon: House,
    },
  ].filter(item =>
    item.label.toLowerCase()
      .includes(query.toLowerCase())
  )

  useEffect(() => {
    if (open) {
      setQuery('')
      setSelected(0)
      inputRef.current?.focus()
    }
  }, [open])

  function choose(path: string) {
    navigate(path)
    onClose()
  }

  if (!open) return null

  return (
    <div
      className="command-overlay"
      onMouseDown={event => {
        if (event.target === event.currentTarget) {
          onClose()
        }
      }}
    >
      <section
        className="command-palette"
        role="dialog"
        aria-modal="true"
        aria-label="Workspace navigation"
        onKeyDown={event => {
          if (event.key === 'Escape') {
            onClose()
          }

          if (event.key === 'ArrowDown') {
            event.preventDefault()

            setSelected(i =>
              Math.min(i + 1, options.length - 1)
            )
          }

          if (event.key === 'ArrowUp') {
            event.preventDefault()
            setSelected(i => Math.max(i - 1, 0))
          }

          if (
            event.key === 'Enter' &&
            options[selected]
          ) {
            event.preventDefault()
            choose(options[selected].path)
          }
        }}
      >
        <div className="command-search">
          <Search size={19} />

          <input
            ref={inputRef}
            value={query}
            placeholder="Search or jump to..."
            onChange={event => {
              setQuery(event.target.value)
              setSelected(0)
            }}
          />

          <button onClick={onClose}>
            <kbd>Esc</kbd>
          </button>
        </div>

        <div className="command-results">
          <small>QUICK NAVIGATION</small>

          {options.map((item, index) => {
            const Icon = item.icon

            return (
              <button
                key={item.path}
                className={
                  'command-item ' +
                  (index === selected ? 'selected' : '')
                }
                onMouseEnter={() => setSelected(index)}
                onClick={() => choose(item.path)}
              >
                <Icon size={16} />
                <span>{item.label}</span>
                <ArrowRight size={14} />
              </button>
            )
          })}

          {!options.length && (
            <p className="command-empty">
              No matching pages.
            </p>
          )}
        </div>

        <footer className="command-footer">
          <span>↑ ↓ Navigate</span>
          <span>Enter Open</span>
          <span>Esc Close</span>
        </footer>
      </section>
    </div>
  )
}
""")

# ==================================================
# 3. SIDEBAR
# ==================================================

write("components/layout/WorkspaceSidebar.tsx", """
import { Link, NavLink } from 'react-router-dom'

import {
  PanelLeft,
  Search,
  ArrowUpRight,
  House,
  X,
} from 'lucide-react'

import Wordmark from '../ui/Wordmark'
import { navigation } from '../../lib/navigation'

interface Props {
  collapsed: boolean
  mobileOpen: boolean
  onToggle: () => void
  onSearch: () => void
  onCloseMobile: () => void
}

export default function WorkspaceSidebar({
  collapsed,
  mobileOpen,
  onToggle,
  onSearch,
  onCloseMobile,
}: Props) {
  return (
    <aside
      className={
        'workspace-sidebar ' +
        (collapsed ? 'collapsed ' : '') +
        (mobileOpen ? 'mobile-open' : '')
      }
    >
      <div className="sidebar-brand">
        <Link to="/" aria-label="NexusDW home">
          <Wordmark compact={collapsed && !mobileOpen} />
        </Link>

        <button
          className="sidebar-collapse"
          onClick={onToggle}
          aria-label="Toggle sidebar"
          title="Toggle sidebar"
        >
          <PanelLeft size={17} />
        </button>

        <button
          className="sidebar-mobile-close"
          onClick={onCloseMobile}
          aria-label="Close navigation"
        >
          <X size={19} />
        </button>
      </div>

      <button
        className="sidebar-search"
        onClick={onSearch}
        aria-label="Search workspace"
      >
        <Search size={16} />
        <span>Search anything</span>
        <kbd>Ctrl K</kbd>
      </button>

      <nav className="sidebar-navigation">
        {navigation.map(group => (
          <section
            className="sidebar-group"
            key={group.group}
          >
            <h3>{group.group}</h3>

            {group.items.map(item => {
              const Icon = item.icon

              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  end={item.path === '/workspace'}
                  onClick={onCloseMobile}
                  title={item.label}
                  aria-label={item.label}
                  className={({ isActive }) =>
                    'sidebar-link ' +
                    (isActive ? 'active' : '')
                  }
                >
                  <Icon size={17} />
                  <span>{item.label}</span>
                </NavLink>
              )
            })}
          </section>
        ))}
      </nav>

      <div className="sidebar-bottom">
        <Link
          to="/"
          className="sidebar-link"
          title="Landing page"
        >
          <House size={16} />
          <span>Landing page</span>
        </Link>

        <a
          href="https://github.com/Jixu-Dev"
          target="_blank"
          rel="noreferrer"
          className="sidebar-link"
          title="GitHub profile"
        >
          <ArrowUpRight size={16} />
          <span>GitHub</span>
        </a>

        <div className="sidebar-version">
          NexusDW / v0.1
        </div>
      </div>
    </aside>
  )
}
""")

# ==================================================
# 4. REUSABLE ANALYTICAL COMPONENTS
# ==================================================

write("components/ui/PageHeader.tsx", """
import type { ReactNode } from 'react'

interface Props {
  title: string
  subtitle?: string
  actions?: ReactNode
}

export default function PageHeader({
  title,
  subtitle,
  actions,
}: Props) {
  return (
    <header className="workspace-page-heading">
      <div>
        <h1>{title}</h1>
        {subtitle && <p>{subtitle}</p>}
      </div>

      {actions && (
        <div className="page-heading-actions">
          {actions}
        </div>
      )}
    </header>
  )
}
""")

write("components/ui/ChartPanel.tsx", """
import type { ReactNode } from 'react'
import { useEffect, useState } from 'react'
import { Maximize2, X } from 'lucide-react'

interface Props {
  title: string
  subtitle?: string
  children: ReactNode
  className?: string
}

export default function ChartPanel({
  title,
  subtitle,
  children,
  className = '',
}: Props) {
  const [expanded, setExpanded] = useState(false)

  useEffect(() => {
    if (!expanded) return

    function escape(event: KeyboardEvent) {
      if (event.key === 'Escape') setExpanded(false)
    }

    window.addEventListener('keydown', escape)

    return () => {
      window.removeEventListener('keydown', escape)
    }
  }, [expanded])

  return (
    <>
      <section className={'analysis-panel ' + className}>
        <header className="analysis-panel-header">
          <div>
            <h2>{title}</h2>
            {subtitle && <p>{subtitle}</p>}
          </div>

          <button
            className="workspace-icon-button"
            onClick={() => setExpanded(true)}
            aria-label={'Expand ' + title}
            title="Expand chart"
          >
            <Maximize2 size={15} />
          </button>
        </header>

        {!expanded && children}
      </section>

      {expanded && (
        <div
          className="chart-modal-overlay"
          onMouseDown={event => {
            if (event.target === event.currentTarget) {
              setExpanded(false)
            }
          }}
        >
          <section
            role="dialog"
            aria-modal="true"
            aria-label={title}
            className="chart-modal"
          >
            <header className="analysis-panel-header">
              <h2>{title}</h2>

              <button
                className="workspace-icon-button"
                onClick={() => setExpanded(false)}
                aria-label="Close expanded chart"
              >
                <X size={20} />
              </button>
            </header>

            {children}
          </section>
        </div>
      )}
    </>
  )
}
""")

write("components/ui/DataState.tsx", """
import { LoaderCircle, CircleAlert } from 'lucide-react'

interface Props {
  loading: boolean
  error: string
}

export default function DataState({
  loading,
  error,
}: Props) {
  if (error) {
    return (
      <div className="workspace-data-state" role="alert">
        <CircleAlert size={18} />
        <span>{error}</span>
      </div>
    )
  }

  if (loading) {
    return (
      <div
        className="workspace-data-state"
        role="status"
      >
        <LoaderCircle
          size={18}
          className="workspace-spinner"
        />
        Loading analytical data...
      </div>
    )
  }

  return null
}
""")

# ==================================================
# 5. EXECUTIVE INTELLIGENCE
# ==================================================

write("pages/workspace/Overview.tsx", """
import { Link } from 'react-router-dom'

import {
  ArrowUpRight,
  Database,
  ShieldCheck,
  Layers,
  Clock,
} from 'lucide-react'

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell,
} from 'recharts'

import PageHeader from '../../components/ui/PageHeader'
import MetricCard from '../../components/ui/MetricCard'
import ChartPanel from '../../components/ui/ChartPanel'
import DataState from '../../components/ui/DataState'

import { useWarehouseData } from '../../hooks/useWarehouseData'

import {
  SalesChart,
  DeliveryChart,
  money,
  number,
} from '../../components/landing/Illustrations'

export default function Overview() {
  const data = useWarehouseData()

  const deliveryRate = data.metric(
    'logistics_on_time_rate'
  )

  const metrics = [
    {
      label: 'Gross sales',
      value: money(data.metric('retail_gross_sales')),
      detail: 'Historical retail',
    },
    {
      label: 'Sales orders',
      value: number(data.metric('retail_sales_orders')),
      detail: 'Historical retail',
    },
    {
      label: 'Closing inventory',
      value: number(
        data.metric('inventory_closing_units')
      ),
      detail: 'Simulated operations',
    },
    {
      label: 'Completed shipments',
      value: number(
        data.metric('logistics_completed_shipments')
      ),
      detail: 'Simulated operations',
    },
    {
      label: 'On-time delivery',
      value: Number.isFinite(deliveryRate)
        ? deliveryRate.toFixed(2) + '%'
        : '—',
      detail: 'Simulated operations',
    },
    {
      label: 'Purchase orders',
      value: number(
        data.metric('procurement_purchase_orders')
      ),
      detail: 'Simulated operations',
    },
  ]

  const monthlyShipments = [...data.logistics]
    .sort((a, b) =>
      String(a.year_month).localeCompare(
        String(b.year_month)
      )
    )
    .map(row => ({
      month: String(row.year_month),
      onTime: Number(row.on_time_shipments),
      late: Number(row.late_shipments),
    }))

  const operatingValues = [
    {
      name: 'Ordered value',
      value: data.metric('procurement_ordered_value'),
      color: 'var(--chart-primary)',
    },
    {
      name: 'Outstanding value',
      value: data.metric(
        'procurement_outstanding_value'
      ),
      color: 'var(--chart-warning)',
    },
  ].filter(item => Number.isFinite(item.value))

  const modules = [
    ['Sales', 'Commercial performance', 'sales'],
    ['Inventory', 'Warehouse and stock', 'inventory'],
    ['Logistics', 'Delivery performance', 'logistics'],
    ['Finance', 'Simulated ledger', 'finance'],
    ['Procurement', 'Supplier operations', 'procurement'],
  ]

  return (
    <div className="workspace-page animate-appear">
      <PageHeader
        title="Overview"
        subtitle="Enterprise performance at a glance."
        actions={
          <span className="workspace-date-label">
            <Clock size={14} />
            Dec 2009 – Dec 2011
          </span>
        }
      />

      <DataState
        loading={data.loading}
        error={data.error}
      />

      <div className="executive-metrics">
        {metrics.map(metric => (
          <MetricCard
            key={metric.label}
            {...metric}
          />
        ))}
      </div>

      <div className="executive-chart-grid">

        <ChartPanel
          title="Sales performance"
          subtitle="Gross sales and net merchandise sales"
          className="wide-panel"
        >
          <div className="workspace-chart-legend">
            <span>
              <i style={{
                background: 'var(--chart-primary)'
              }} />
              Gross sales
            </span>

            <span>
              <i style={{
                background: 'var(--chart-secondary)'
              }} />
              Net merchandise sales
            </span>
          </div>

          <SalesChart rows={data.sales} />

          <p className="chart-note">
            December 2011 is a partial month.
          </p>
        </ChartPanel>

        <ChartPanel
          title="Delivery performance"
          subtitle="Completed shipments"
        >
          <DeliveryChart rows={data.logistics} />
        </ChartPanel>

        <ChartPanel
          title="Shipment activity"
          subtitle="Monthly delivery outcomes"
          className="wide-panel"
        >
          <div className="workspace-chart-legend">
            <span>
              <i style={{
                background: 'var(--chart-positive)'
              }} />
              On time
            </span>
            <span>
              <i style={{
                background: 'var(--chart-negative)'
              }} />
              Late
            </span>
          </div>

          <div className="workspace-chart">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={monthlyShipments}>
                <CartesianGrid
                  vertical={false}
                  stroke="var(--chart-grid)"
                  strokeDasharray="3 5"
                />

                <XAxis
                  dataKey="month"
                  tick={{
                    fill: 'var(--text-muted)',
                    fontSize: 10,
                  }}
                  axisLine={false}
                  tickLine={false}
                />

                <YAxis
                  tick={{
                    fill: 'var(--text-muted)',
                    fontSize: 10,
                  }}
                  axisLine={false}
                  tickLine={false}
                />

                <Tooltip
                  contentStyle={{
                    background: 'var(--surface)',
                    border: '1px solid var(--border)',
                    color: 'var(--foreground)',
                  }}
                />

                <Bar
                  name="On time"
                  dataKey="onTime"
                  stackId="shipments"
                  fill="var(--chart-positive)"
                />

                <Bar
                  name="Late"
                  dataKey="late"
                  stackId="shipments"
                  fill="var(--chart-negative)"
                  radius={[3, 3, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartPanel>

        <ChartPanel
          title="Procurement value"
          subtitle="Full-period simulated operations"
        >
          <div className="workspace-chart">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={operatingValues}
                layout="vertical"
              >
                <XAxis type="number" hide />

                <YAxis
                  type="category"
                  dataKey="name"
                  width={110}
                  tick={{
                    fill: 'var(--text-secondary)',
                    fontSize: 11,
                  }}
                  axisLine={false}
                  tickLine={false}
                />

                <Tooltip
                  formatter={value => money(Number(value))}
                  contentStyle={{
                    background: 'var(--surface)',
                    border: '1px solid var(--border)',
                    color: 'var(--foreground)',
                  }}
                />

                <Bar dataKey="value" radius={4}>
                  {operatingValues.map(item => (
                    <Cell
                      key={item.name}
                      fill={item.color}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="procurement-values">
            {operatingValues.map(item => (
              <div key={item.name}>
                <span>{item.name}</span>
                <strong>{money(item.value)}</strong>
              </div>
            ))}
          </div>
        </ChartPanel>

      </div>

      <section className="workspace-section">
        <h2>Business analytics</h2>

        <div className="business-module-list">
          {modules.map(([title, detail, path]) => (
            <Link
              key={path}
              to={'/workspace/' + path}
              className="business-module"
            >
              <div>
                <strong>{title}</strong>
                <span>{detail}</span>
              </div>

              <ArrowUpRight size={17} />
            </Link>
          ))}
        </div>
      </section>

      <section className="workspace-section">
        <h2>Warehouse evidence</h2>

        <div className="engineering-summary">
          {[
            [
              Database,
              'Public datasets',
              String(data.catalog?.dataset_count ?? '—'),
              '/workspace/explorer',
            ],
            [
              Layers,
              'Analytics marts',
              '16',
              '/workspace/architecture',
            ],
            [
              ShieldCheck,
              'Recorded dbt tests',
              '186/186',
              '/workspace/quality',
            ],
          ].map(([Icon, label, value, path]) => {
            const EvidenceIcon = Icon as typeof Database

            return (
              <Link
                key={String(label)}
                to={String(path)}
                className="evidence-item"
              >
                <EvidenceIcon size={19} />
                <span>{String(label)}</span>
                <strong>{String(value)}</strong>
              </Link>
            )
          })}
        </div>
      </section>

      <footer className="workspace-disclosure">
        Historical retail data and simulated operational records.
        Engineering statistics reflect recorded local executions.
      </footer>
    </div>
  )
}
""")

# ==================================================
# 6. ANALYTICS DIRECTORY
# ==================================================

write("pages/workspace/Analytics.tsx", """
import { Link } from 'react-router-dom'
import { ArrowUpRight } from 'lucide-react'

import PageHeader from '../../components/ui/PageHeader'
import { navigation } from '../../lib/navigation'

export default function Analytics() {
  const modules = navigation.find(
    group => group.group === 'Business intelligence'
  )?.items ?? []

  return (
    <div className="workspace-page animate-appear">
      <PageHeader
        title="Analytics"
        subtitle="Explore each business domain."
      />

      <div className="analytics-directory">
        {modules.map(item => {
          const Icon = item.icon

          return (
            <Link
              key={item.path}
              to={item.path}
              className="analytics-directory-item"
            >
              <Icon size={23} />
              <h2>{item.label}</h2>
              <ArrowUpRight size={18} />
            </Link>
          )
        })}
      </div>
    </div>
  )
}
""")

# ==================================================
# 7. MODULE PLACEHOLDERS
# Explicitly labelled until connected to real data.
# ==================================================

write("pages/workspace/ModulePreview.tsx", """
import { useLocation } from 'react-router-dom'
import { allNavigation } from '../../lib/navigation'
import PageHeader from '../../components/ui/PageHeader'

export default function ModulePreview() {
  const { pathname } = useLocation()

  const item = allNavigation.find(
    option => option.path === pathname
  )

  const Icon = item?.icon

  return (
    <div className="workspace-page animate-appear">
      <PageHeader title={item?.label ?? 'Workspace'} />

      <div className="module-preview-state">
        {Icon && <Icon size={32} />}

        <h2>{item?.label ?? 'Module'}</h2>

        <p>
          This module is awaiting implementation.
        </p>

        <span>Development preview</span>
      </div>
    </div>
  )
}
""")

# ==================================================
# 8. COMPLETE WORKSPACE SHELL
# ==================================================

write("pages/Workspace.tsx", """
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
                  element={<ModulePreview />}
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
""")

# ==================================================
# 9. MONOCHROME WORKSPACE STYLES
# ==================================================

write("styles/workspace.css", """
.workspace-shell {
  display: grid;
  grid-template-columns: 242px minmax(0, 1fr);
  min-height: 100vh;
  background: var(--background);
  color: var(--foreground);
  transition: grid-template-columns 280ms var(--ease-reveal);
}

.workspace-shell.sidebar-is-collapsed {
  grid-template-columns: 64px minmax(0, 1fr);
}

.workspace-sidebar {
  position: sticky;
  top: 0;
  height: 100dvh;
  display: flex;
  flex-direction: column;
  min-width: 0;
  overflow: hidden;
  background: var(--background);
  border-right: 1px solid var(--border);
}

.sidebar-brand {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  height: 74px;
  padding: 0 20px;
  flex-shrink: 0;
}

.sidebar-brand .nexus-wordmark {
  width: 132px;
}

.sidebar-collapse,
.sidebar-mobile-close,
.workspace-desktop-toggle,
.workspace-mobile-menu,
.workspace-icon-button {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 32px;
  height: 32px;
  border-radius: 6px;
  color: var(--text-secondary);
}

.sidebar-collapse:hover,
.workspace-icon-button:hover,
.workspace-desktop-toggle:hover {
  background: var(--surface-hover);
  color: var(--foreground);
}

.sidebar-mobile-close,
.workspace-mobile-menu {
  display: none;
}

.sidebar-search {
  display: flex;
  align-items: center;
  gap: 9px;
  margin: 8px 14px 22px;
  padding: 9px;
  border: 1px solid var(--border);
  border-radius: 6px;
  color: var(--text-muted);
  font-size: 11px;
  white-space: nowrap;
}

.sidebar-search svg {
  flex-shrink: 0;
}

.sidebar-search kbd {
  margin-left: auto;
  font-size: 9px;
}

.sidebar-navigation {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 0 12px 20px;
}

.sidebar-group {
  margin-bottom: 24px;
}

.sidebar-group h3 {
  padding: 0 10px 9px;
  color: var(--text-muted);
  font-size: 10px;
  font-weight: 500;
  white-space: nowrap;
}

.sidebar-link {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 8px 10px;
  min-height: 36px;
  margin-bottom: 2px;
  border-radius: 6px;
  color: var(--text-secondary);
  font-size: 12px;
  white-space: nowrap;
  transition: background-color 160ms, color 160ms;
}

.sidebar-link svg {
  flex-shrink: 0;
}

.sidebar-link:hover {
  background: var(--surface-hover);
  color: var(--foreground);
}

.sidebar-link.active {
  background: var(--surface-active);
  color: var(--foreground);
  font-weight: 550;
}

.sidebar-bottom {
  padding: 15px 12px;
  border-top: 1px solid var(--border);
}

.sidebar-version {
  margin: 14px 10px 3px;
  color: var(--text-muted);
  font-size: 10px;
}

.workspace-sidebar.collapsed .sidebar-brand {
  padding: 0 18px;
}

.workspace-sidebar.collapsed .nexus-wordmark {
  width: 27px;
}

.workspace-sidebar.collapsed .sidebar-collapse,
.workspace-sidebar.collapsed .sidebar-link span,
.workspace-sidebar.collapsed .sidebar-search span,
.workspace-sidebar.collapsed .sidebar-search kbd,
.workspace-sidebar.collapsed .sidebar-group h3,
.workspace-sidebar.collapsed .sidebar-version {
  display: none;
}

.workspace-sidebar.collapsed .sidebar-search {
  justify-content: center;
  margin-inline: 10px;
}

.workspace-sidebar.collapsed .sidebar-link {
  justify-content: center;
  padding: 9px;
}

.workspace-body {
  min-width: 0;
}

.workspace-topbar {
  position: sticky;
  top: 0;
  z-index: 30;
  background: var(--background);
  min-height: 66px;
  padding: 0 30px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid var(--border);
}

.workspace-breadcrumb,
.workspace-topbar-actions,
.workspace-global-search {
  display: flex;
  align-items: center;
  gap: 12px;
}

.workspace-breadcrumb {
  color: var(--text-muted);
  font-size: 12px;
}

.workspace-breadcrumb strong {
  color: var(--foreground);
  font-weight: 500;
}

.workspace-global-search {
  color: var(--text-secondary);
  padding: 8px 12px;
  border: 1px solid var(--border);
  border-radius: 6px;
  font-size: 12px;
}

.workspace-global-search kbd {
  color: var(--text-muted);
  font-size: 10px;
}

.workspace-main {
  padding: 38px 40px 60px;
  max-width: 1800px;
  margin-inline: auto;
}

.workspace-page-heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 34px;
}

.workspace-page-heading h1 {
  font-size: clamp(29px, 3vw, 39px);
  font-weight: 550;
  line-height: 1.15;
  letter-spacing: -.05em;
}

.workspace-page-heading p {
  margin-top: 9px;
  color: var(--text-secondary);
  font-size: 13px;
}

.page-heading-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.workspace-date-label {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--text-secondary);
  font-size: 12px;
}

.executive-metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  margin-bottom: 20px;
}

.executive-metrics .metric-card {
  gap: 14px;
  padding: 23px;
}

.executive-metrics .metric-value {
  font-size: clamp(27px, 3vw, 36px);
}

.executive-chart-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.65fr) minmax(0, 1fr);
  gap: 18px;
}

.analysis-panel {
  min-width: 0;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 9px;
  padding: 22px;
}

.analysis-panel-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 23px;
}

.analysis-panel-header h2 {
  font-size: 15px;
  font-weight: 550;
  letter-spacing: -.02em;
}

.analysis-panel-header p {
  color: var(--text-muted);
  font-size: 11px;
  margin-top: 5px;
}

.workspace-chart-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin-bottom: 17px;
}

.workspace-chart-legend span {
  display: flex;
  align-items: center;
  gap: 7px;
  color: var(--text-secondary);
  font-size: 11px;
}

.workspace-chart-legend i {
  width: 7px;
  height: 7px;
  border-radius: 2px;
}

.workspace-chart {
  width: 100%;
  height: 270px;
}

.chart-note {
  color: var(--text-muted);
  font-size: 10px;
  margin-top: 13px;
}

.procurement-values {
  display: flex;
  flex-direction: column;
  gap: 10px;
  font-size: 12px;
}

.procurement-values > div {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}

.procurement-values span {
  color: var(--text-secondary);
}

.procurement-values strong {
  font-weight: 550;
  font-variant-numeric: tabular-nums;
}

.workspace-section {
  margin-top: 48px;
}

.workspace-section > h2 {
  font-size: 18px;
  font-weight: 550;
  margin-bottom: 19px;
  letter-spacing: -.025em;
}

.business-module-list {
  border: 1px solid var(--border);
  border-radius: 9px;
  overflow: hidden;
}

.business-module {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 17px 21px;
  transition: background-color 180ms;
}

.business-module + .business-module {
  border-top: 1px solid var(--border);
}

.business-module:hover {
  background: var(--surface-hover);
}

.business-module div {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.business-module strong {
  font-size: 13px;
  font-weight: 500;
}

.business-module span,
.business-module svg {
  color: var(--text-muted);
  font-size: 11px;
}

.engineering-summary {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
}

.evidence-item {
  display: flex;
  flex-direction: column;
  gap: 13px;
  padding: 22px;
  border: 1px solid var(--border);
  border-radius: 9px;
}

.evidence-item:hover {
  background: var(--surface-hover);
}

.evidence-item span {
  color: var(--text-muted);
  font-size: 12px;
}

.evidence-item strong {
  font-size: 26px;
  font-weight: 550;
  letter-spacing: -.05em;
}

.workspace-disclosure {
  margin-top: 45px;
  color: var(--text-muted);
  font-size: 11px;
}

.workspace-data-state {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 16px;
  margin-bottom: 18px;
  border: 1px solid var(--border);
  border-radius: 7px;
  color: var(--text-secondary);
}

.workspace-spinner {
  animation: spin 1s linear infinite;
}

.analytics-directory {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 15px;
}

.analytics-directory-item {
  display: flex;
  align-items: center;
  gap: 17px;
  padding: 28px;
  border: 1px solid var(--border);
  border-radius: 9px;
}

.analytics-directory-item:hover {
  background: var(--surface-hover);
}

.analytics-directory-item h2 {
  flex: 1;
  font-size: 16px;
  font-weight: 500;
}

.module-preview-state {
  min-height: 430px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  color: var(--text-secondary);
  text-align: center;
}

.module-preview-state h2 {
  font-size: 23px;
  color: var(--foreground);
  font-weight: 550;
}

.module-preview-state span {
  font-size: 11px;
  color: var(--text-muted);
}

.command-overlay,
.chart-modal-overlay {
  position: fixed;
  inset: 0;
  z-index: 200;
  background: var(--overlay);
  backdrop-filter: blur(4px);
  display: flex;
  justify-content: center;
  align-items: flex-start;
  padding: 12vh 20px 20px;
}

.command-palette {
  width: min(100%, 560px);
  background: var(--surface);
  border: 1px solid var(--border-strong);
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 20px 60px rgba(0,0,0,.25);
  animation: enter-up 220ms var(--ease-reveal);
}

.command-search {
  display: flex;
  align-items: center;
  gap: 13px;
  padding: 20px;
  border-bottom: 1px solid var(--border);
  color: var(--text-secondary);
}

.command-search input {
  flex: 1;
  min-width: 0;
  background: transparent;
  border: 0;
  outline: none;
  font-size: 15px;
  color: var(--foreground);
}

.command-search kbd {
  font-size: 11px;
  color: var(--text-muted);
}

.command-results {
  padding: 12px;
  max-height: 45vh;
  overflow-y: auto;
}

.command-results > small {
  display: block;
  padding: 7px 9px 12px;
  color: var(--text-muted);
  font-size: 10px;
}

.command-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 11px;
  border-radius: 6px;
  font-size: 13px;
  color: var(--text-secondary);
}

.command-item span {
  flex: 1;
  text-align: left;
}

.command-item.selected {
  background: var(--surface-active);
  color: var(--foreground);
}

.command-empty {
  padding: 25px;
  color: var(--text-muted);
}

.command-footer {
  display: flex;
  gap: 18px;
  padding: 12px 20px;
  border-top: 1px solid var(--border);
  color: var(--text-muted);
  font-size: 10px;
}

.chart-modal-overlay {
  align-items: center;
  padding: 25px;
}

.chart-modal {
  width: min(100%, 1150px);
  max-height: 90vh;
  overflow: auto;
  padding: 32px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
}

.chart-modal .workspace-chart,
.chart-modal .nx-chart {
  height: min(55vh, 500px);
}

.chart-modal .delivery-chart {
  height: min(45vh, 450px);
}

.mobile-sidebar-overlay {
  display: none;
}

@media (max-width: 1150px) {
  .workspace-main {
    padding: 30px 25px;
  }

  .executive-chart-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 800px) {
  .workspace-shell,
  .workspace-shell.sidebar-is-collapsed {
    grid-template-columns: minmax(0, 1fr);
  }

  .workspace-sidebar {
    position: fixed;
    top: 0;
    bottom: 0;
    left: 0;
    width: 250px;
    z-index: 100;
    transform: translateX(-100%);
    transition: transform 250ms var(--ease-reveal);
  }

  .workspace-sidebar.mobile-open {
    transform: translateX(0);
  }

  .workspace-sidebar.mobile-open .sidebar-link span,
  .workspace-sidebar.mobile-open .sidebar-search span,
  .workspace-sidebar.mobile-open .sidebar-group h3 {
    display: initial;
  }

  .workspace-sidebar.mobile-open .sidebar-link {
    justify-content: flex-start;
  }

  .workspace-sidebar.mobile-open .nexus-wordmark {
    width: 132px;
  }

  .sidebar-collapse,
  .workspace-desktop-toggle {
    display: none;
  }

  .sidebar-mobile-close,
  .workspace-mobile-menu {
    display: grid;
  }

  .mobile-sidebar-overlay {
    display: block;
    position: fixed;
    inset: 0;
    z-index: 90;
    background: var(--overlay);
  }

  .workspace-topbar {
    padding: 0 15px;
    min-height: 60px;
  }

  .workspace-main {
    padding: 26px 18px;
  }

  .workspace-global-search span,
  .workspace-global-search kbd {
    display: none;
  }

  .executive-metrics {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }

  .executive-metrics .metric-card {
    padding: 16px;
  }

  .engineering-summary {
    grid-template-columns: 1fr;
  }

  .workspace-page-heading {
    flex-wrap: wrap;
  }

  .analytics-directory {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 420px) {
  .executive-metrics .metric-value {
    font-size: 24px;
  }

  .analysis-panel {
    padding: 15px;
  }

  .workspace-breadcrumb {
    gap: 6px;
  }
}
""")

# ==================================================
# 10. LANDING PAGE NAVIGATION CONNECTIONS
# ==================================================

landing = SRC / "pages/LandingPage.tsx"
content = landing.read_text(encoding="utf-8-sig")

connections = {
    "Sources": "architecture",
    "Warehouse": "architecture",
    "Analytics marts": "analytics",
    "SQL workspace": "sql",
    "Data explorer": "explorer",
    "Data quality": "quality",
    "Performance": "performance",
    "Pipelines": "pipelines",
    "Historical replay": "replay",
}

import re

for title, route in connections.items():
    pattern = (
        r'(title="' + re.escape(title) +
        r'"[^>]*?to=")/workspace(")'
    )

    content = re.sub(
        pattern,
        lambda match:
            match.group(1) +
            "/workspace/" + route +
            match.group(2),
        content,
        count=1,
        flags=re.DOTALL
    )

landing.write_text(content, encoding="utf-8")

print("UPDATED: Landing showcase navigation")

print("=" * 75)
print("NEXUSDW WORKSPACE FOUNDATION GENERATED")
print("=" * 75)
print("Workspace shell: CREATED")
print("Collapsible sidebar: CREATED")
print("Responsive mobile navigation: CREATED")
print("Command palette: CREATED")
print("Keyboard navigation: CREATED")
print("Executive dashboard: CREATED")
print("Expandable analytical charts: CREATED")
print("Business analytics directory: CREATED")
print("Module routes: CREATED")
print("Landing design: PRESERVED")
print("Dual themes: PRESERVED")
print("Public datasets: PRESERVED")
print(f"Backup: {BACKUP}")
print("=" * 75)
