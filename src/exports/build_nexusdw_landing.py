from pathlib import Path
from datetime import datetime
import shutil

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "apps/web"
SRC = WEB / "src"

BACKUP = (
    ROOT / "data/processed/web_source_backups"
    / ("landing_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
)

for required in [
    "components/ui/Wordmark.tsx",
    "components/ui/ThemeToggle.tsx",
    "styles/tokens.css",
    "lib/data.ts"
]:
    if not (SRC / required).exists():
        raise FileNotFoundError(required)

shutil.copytree(SRC, BACKUP)

def write(relative, content):
    path = WEB / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")
    print(f"CREATED: {relative}")

# ==================================================
# REAL ANALYTICAL DATA HOOK
# ==================================================

write("src/hooks/useWarehouseData.ts", r"""
import { useEffect, useState } from 'react'
import { loadCatalog, loadDataset } from '../lib/data'
import type { Catalog, DataRow } from '../types/catalog'

export function useWarehouseData() {
  const [catalog, setCatalog] = useState<Catalog | null>(null)
  const [kpis, setKpis] = useState<DataRow[]>([])
  const [sales, setSales] = useState<DataRow[]>([])
  const [logistics, setLogistics] = useState<DataRow[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true

    async function load() {
      try {
        const c = await loadCatalog()

        const [k, s, l] = await Promise.all([
          loadDataset(c, 'mart_executive_kpis'),
          loadDataset(c, 'mart_sales_monthly'),
          loadDataset(c, 'mart_logistics_monthly'),
        ])

        if (active) {
          setCatalog(c)
          setKpis(k)
          setSales(s)
          setLogistics(l)
        }
      } catch (e) {
        if (active) {
          setError(e instanceof Error ? e.message : String(e))
        }
      }
    }

    void load()

    return () => { active = false }
  }, [])

  function metric(name: string) {
    const row = kpis.find(r => r.metric_name === name)
    return Number(row?.metric_value ?? NaN)
  }

  return {
    catalog,
    kpis,
    sales,
    logistics,
    metric,
    error,
    loading: !catalog && !error,
  }
}
""")

# ==================================================
# PRODUCT ILLUSTRATIONS
# ==================================================

write("src/components/landing/Illustrations.tsx", r"""
import {
  Database, Layers, ChartNoAxesCombined,
  Terminal, ShieldCheck, Workflow, Search,
  ChevronRight, Check, FileCode, Table2,
  LayoutDashboard, PanelLeft, Clock,
} from 'lucide-react'

import {
  ResponsiveContainer, LineChart, Line,
  CartesianGrid, XAxis, YAxis, Tooltip,
  PieChart, Pie, Cell,
  BarChart, Bar,
} from 'recharts'

import Wordmark from '../ui/Wordmark'
import type { DataRow, Catalog } from '../../types/catalog'

export function number(value: number) {
  return Number.isFinite(value)
    ? new Intl.NumberFormat('en-GB').format(value)
    : '—'
}

export function money(value: number) {
  return Number.isFinite(value)
    ? new Intl.NumberFormat('en-GB', {
        style: 'currency',
        currency: 'GBP',
        notation: 'compact',
        maximumFractionDigits: 2,
      }).format(value)
    : '—'
}

export function SalesChart({ rows }: { rows: DataRow[] }) {
  const data = [...rows]
    .sort((a, b) =>
      String(a.year_month).localeCompare(String(b.year_month))
    )
    .map(r => ({
      month: String(r.year_month),
      gross: Number(r.gross_sales),
      net: Number(r.net_merchandise_sales),
    }))

  if (!data.length) return <div className="empty-chart">No data loaded</div>

  return (
    <div className="nx-chart">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data}>
          <CartesianGrid
            vertical={false}
            stroke="var(--chart-grid)"
            strokeDasharray="3 5"
          />
          <XAxis
            dataKey="month"
            tick={{ fontSize: 10, fill: 'var(--text-muted)' }}
            axisLine={false}
            tickLine={false}
            interval="preserveStartEnd"
          />
          <YAxis
            tickFormatter={v => `£${(Number(v) / 1000000).toFixed(1)}M`}
            tick={{ fontSize: 10, fill: 'var(--text-muted)' }}
            axisLine={false}
            tickLine={false}
            width={52}
          />
          <Tooltip
            formatter={v => money(Number(v))}
            contentStyle={{
              background: 'var(--surface)',
              border: '1px solid var(--border)',
              color: 'var(--foreground)',
              borderRadius: 8,
            }}
          />
          <Line
            name="Gross sales"
            type="monotone"
            dataKey="gross"
            stroke="var(--chart-primary)"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
          />
          <Line
            name="Net merchandise sales"
            type="monotone"
            dataKey="net"
            stroke="var(--chart-secondary)"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

export function DeliveryChart({ rows }: { rows: DataRow[] }) {
  const onTime = rows.reduce(
    (sum, row) => sum + Number(row.on_time_shipments ?? 0), 0
  )

  const late = rows.reduce(
    (sum, row) => sum + Number(row.late_shipments ?? 0), 0
  )

  const total = onTime + late

  const data = [
    { name: 'On time', value: onTime },
    { name: 'Late', value: late },
  ]

  if (!total) return <div className="empty-chart">No data loaded</div>

  return (
    <>
      <div className="delivery-chart">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              dataKey="value"
              nameKey="name"
              innerRadius="64%"
              outerRadius="88%"
              stroke="none"
              isAnimationActive={false}
            >
              <Cell fill="var(--chart-positive)" />
              <Cell fill="var(--chart-negative)" />
            </Pie>
            <Tooltip />
          </PieChart>
        </ResponsiveContainer>
        <div className="delivery-center">
          <strong>{(onTime / total * 100).toFixed(2)}%</strong>
          <small>On time</small>
        </div>
      </div>

      <div className="chart-legend">
        <span>On time · {number(onTime)}</span>
        <span>Late · {number(late)}</span>
      </div>
    </>
  )
}

interface DashboardProps {
  metric: (name: string) => number
  sales: DataRow[]
  logistics: DataRow[]
}

export function DashboardPreview({
  metric, sales, logistics,
}: DashboardProps) {
  const navigation = [
    [LayoutDashboard, 'Overview'],
    [ChartNoAxesCombined, 'Analytics'],
    [Database, 'Data Explorer'],
    [Terminal, 'SQL Workspace'],
    [Layers, 'Architecture'],
    [Workflow, 'Pipelines'],
    [ShieldCheck, 'Data Quality'],
  ] as const

  const metrics = [
    ['Gross sales', money(metric('retail_gross_sales'))],
    ['Sales orders', number(metric('retail_sales_orders'))],
    ['Closing stock', number(metric('inventory_closing_units'))],
    ['Shipments', number(metric('logistics_completed_shipments'))],
  ]

  return (
    <div className="hero-dashboard">
      <aside className="preview-sidebar">
        <Wordmark />
        <div className="preview-search">
          <Search size={13} /> Search
        </div>

        {navigation.map(([Icon, label], i) => (
          <div
            key={label}
            className={`preview-nav ${i === 0 ? 'selected' : ''}`}
          >
            <Icon size={15} />
            {label}
          </div>
        ))}
      </aside>

      <div className="preview-main">
        <div className="preview-toolbar">
          <span>Workspace <ChevronRight size={12} /> Overview</span>
          <PanelLeft size={16} />
        </div>

        <div className="preview-content">
          <h3>Enterprise overview</h3>
          <p>Historical retail and simulated operations</p>

          <div className="preview-metrics">
            {metrics.map(([label, value]) => (
              <div className="preview-metric" key={label}>
                <small>{label}</small>
                <strong>{value}</strong>
              </div>
            ))}
          </div>

          <div className="preview-chart-grid">
            <div className="preview-panel">
              <h4>Monthly sales</h4>
              <SalesChart rows={sales} />
            </div>

            <div className="preview-panel">
              <h4>Delivery performance</h4>
              <DeliveryChart rows={logistics} />
            </div>
          </div>

          <div className="preview-panel quality-strip">
            <ShieldCheck size={17} />
            <span>Recorded dbt validation</span>
            <strong>186 / 186</strong>
          </div>
        </div>
      </div>
    </div>
  )
}

export function ArchitectureFlow() {
  const nodes = [
    ['Sources', 'Retail & operations'],
    ['Bronze', 'Raw records'],
    ['Silver', 'Validated data'],
    ['Gold', 'Dimensional model'],
    ['Marts', 'Business analytics'],
  ]

  return (
    <div className="architecture-visual">
      <div className="architecture-nodes">
        {nodes.map(([title, detail], i) => (
          <div className="architecture-item" key={title}>
            <div className="architecture-node">
              <Layers size={18} />
              <span>{title}</span>
              <small>{detail}</small>
            </div>
            {i < nodes.length - 1 && (
              <div className="architecture-connector">
                <span />
              </div>
            )}
          </div>
        ))}
      </div>

      <svg
        viewBox="0 0 1000 130"
        className="architecture-lines"
        aria-hidden="true"
      >
        <path
          d="M90 0 V65 Q90 80 110 80 H890
             Q910 80 910 60 V0"
          fill="none"
          stroke="var(--border-strong)"
        />
        <path
          d="M295 0 V60 Q295 80 315 80
             M500 0 V80
             M705 0 V60 Q705 80 685 80
             M500 80 V130"
          fill="none"
          stroke="var(--border-strong)"
        />
        <path
          d="M90 0 V65 Q90 80 110 80 H890
             Q910 80 910 60 V0"
          fill="none"
          stroke="var(--text-muted)"
          className="flow-path"
        />
      </svg>
    </div>
  )
}

export function SourceIllustration() {
  return (
    <div className="floating-ui source-illustration">
      {[
        ['Retail', '1,067,371'],
        ['Inventory', '200,000'],
        ['Shipment events', '150,000'],
        ['Finance', '100,000'],
        ['Procurement', '50,000'],
      ].map(([name, value]) => (
        <div className="illustration-row" key={name}>
          <Database size={15} />
          <span>{name}</span>
          <strong>{value}</strong>
        </div>
      ))}
    </div>
  )
}

export function ModelIllustration() {
  return (
    <div className="floating-ui">
      <div className="illustration-heading">
        <Layers size={16} /> Warehouse model
      </div>

      {[
        'dim_date',
        'dim_product',
        'dim_customer',
        'fact_retail_sales',
        'fact_inventory_movements',
      ].map(name => (
        <div className="illustration-row" key={name}>
          <Table2 size={14} />
          <code>{name}</code>
        </div>
      ))}
    </div>
  )
}

export function MartsIllustration() {
  return (
    <div className="floating-ui">
      <div className="illustration-heading">
        <ChartNoAxesCombined size={16} /> Business marts
      </div>

      {[
        'Sales',
        'Inventory',
        'Logistics',
        'Finance',
        'Procurement',
      ].map(name => (
        <div className="illustration-row" key={name}>
          <ChevronRight size={14} />
          <span>{name}</span>
        </div>
      ))}
    </div>
  )
}

export function SQLIllustration({ rows }: { rows: DataRow[] }) {
  return (
    <div className="floating-ui sql-illustration">
      <div className="illustration-heading">
        <FileCode size={15} /> monthly_sales.sql
      </div>

      <pre>{`SELECT
  year_month,
  gross_sales
FROM mart_sales_monthly
ORDER BY year_month;`}</pre>

      <div className="illustration-table">
        <table>
          <thead>
            <tr>
              <th>year_month</th>
              <th>gross_sales</th>
            </tr>
          </thead>
          <tbody>
            {rows.slice(0, 4).map((row, i) => (
              <tr key={i}>
                <td>{String(row.year_month)}</td>
                <td>{money(Number(row.gross_sales))}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <small>SQL workspace preview</small>
    </div>
  )
}

export function ExplorerIllustration({
  catalog,
}: { catalog: Catalog | null }) {
  return (
    <div className="floating-ui">
      <div className="illustration-heading">
        <Database size={16} /> Dataset explorer
      </div>

      <div className="preview-search">
        <Search size={14} /> Search datasets
      </div>

      {catalog?.datasets.slice(0, 6).map(dataset => (
        <div className="illustration-row" key={dataset.name}>
          <Table2 size={14} />
          <code>{dataset.name}</code>
        </div>
      ))}

      <small>{catalog?.dataset_count ?? '—'} published datasets</small>
    </div>
  )
}

export function QualityIllustration() {
  return (
    <div className="floating-ui">
      <div className="illustration-heading">
        <ShieldCheck size={16} /> Validation results
      </div>

      {[
        ['dbt tests', '186 / 186'],
        ['Verified exports', '84'],
        ['Data comparisons', '1,224,054'],
        ['Executive KPI checks', '15 / 15'],
      ].map(([label, value]) => (
        <div className="illustration-row" key={label}>
          <Check size={15} />
          <span>{label}</span>
          <strong>{value}</strong>
        </div>
      ))}

      <small>Recorded engineering results</small>
    </div>
  )
}

export function BenchmarkIllustration() {
  const data = [
    { name: 'Gold', ms: 185.05 },
    { name: 'Mart', ms: 0.04 },
  ]

  return (
    <div className="floating-ui benchmark-illustration">
      <div className="illustration-heading">
        Monthly sales benchmark
      </div>

      <strong className="illustration-big">4,626×</strong>
      <small>Observed query speedup</small>

      <div className="benchmark-chart">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} layout="vertical">
            <XAxis type="number" hide />
            <YAxis
              type="category"
              dataKey="name"
              width={45}
              tick={{ fill: 'var(--text-muted)', fontSize: 12 }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip formatter={v => `${v} ms`} />
            <Bar
              dataKey="ms"
              fill="var(--chart-neutral)"
              radius={3}
              isAnimationActive={false}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <small>185.05 ms → 0.04 ms · Local warm-cache test</small>
    </div>
  )
}

export function PipelineIllustration() {
  return (
    <div className="floating-ui">
      <div className="illustration-heading">
        <Workflow size={16} /> Pipeline stages
      </div>

      {[
        'Source validation',
        'Bronze ingestion',
        'Silver transformation',
        'Gold warehouse',
        'dbt analytics build',
        'Export validation',
      ].map(stage => (
        <div className="illustration-row" key={stage}>
          <Check size={15} />
          <span>{stage}</span>
        </div>
      ))}

      <small>Previously completed local pipeline</small>
    </div>
  )
}

export function ReplayIllustration() {
  return (
    <div className="floating-ui">
      <div className="illustration-heading">
        <Clock size={16} /> Historical replay
      </div>

      <div className="replay-date">December 2009</div>

      <div className="replay-track">
        <div />
      </div>

      <div className="replay-labels">
        <span>2009</span>
        <span>2010</span>
        <span>2011</span>
      </div>

      <small>Historical progression · Planned interaction</small>
    </div>
  )
}
""")

# ==================================================
# COMPLETE LANDING PAGE
# ==================================================

write("src/pages/LandingPage.tsx", r"""
import type { ReactNode } from 'react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight, ArrowUpRight, Github, Menu, X,
} from 'lucide-react'

import Wordmark from '../components/ui/Wordmark'
import ThemeToggle from '../components/ui/ThemeToggle'
import Reveal from '../components/ui/Reveal'
import { useWarehouseData } from '../hooks/useWarehouseData'

import {
  DashboardPreview,
  ArchitectureFlow,
  SourceIllustration,
  ModelIllustration,
  MartsIllustration,
  SQLIllustration,
  ExplorerIllustration,
  QualityIllustration,
  BenchmarkIllustration,
  PipelineIllustration,
  ReplayIllustration,
} from '../components/landing/Illustrations'

const REPO = 'https://github.com/Jixu-Dev'

function Heading({
  title, subtitle,
}: { title: string; subtitle: string }) {
  return (
    <Reveal className="landing-section-heading">
      <h2>{title}</h2>
      <p>{subtitle}</p>
    </Reveal>
  )
}

function Showcase({
  children, title, description, to,
}: {
  children: ReactNode
  title: string
  description: string
  to: string
}) {
  return (
    <Link className="joined-panel" to={to}>
      <div className="joined-art">{children}</div>

      <div className="joined-caption">
        <p>
          <strong>{title}.</strong> {description}
        </p>
        <span className="circle-arrow">
          <ArrowRight size={16} />
        </span>
      </div>
    </Link>
  )
}

export default function LandingPage() {
  const data = useWarehouseData()
  const [menuOpen, setMenuOpen] = useState(false)

  return (
    <div className="landing-page">

      <header className="landing-navbar">
        <div className="landing-nav-inner">
          <Link to="/" aria-label="NexusDW home">
            <Wordmark />
          </Link>

          <nav className={`landing-nav-links ${menuOpen ? 'open' : ''}`}>
            <a href="#product" onClick={() => setMenuOpen(false)}>Product</a>
            <a href="#architecture" onClick={() => setMenuOpen(false)}>Architecture</a>
            <a href="#engineering" onClick={() => setMenuOpen(false)}>Engineering</a>
          </nav>

          <div className="landing-nav-actions">
            <ThemeToggle />

            <a
              href={REPO}
              target="_blank"
              rel="noreferrer"
              aria-label="GitHub profile"
              className="github-link"
            >
              <Github size={19} />
            </a>

            <Link className="landing-button small" to="/workspace">
              Workspace <ArrowUpRight size={14} />
            </Link>

            <button
              className="mobile-menu-button"
              aria-label="Toggle navigation"
              aria-expanded={menuOpen}
              onClick={() => setMenuOpen(!menuOpen)}
            >
              {menuOpen ? <X size={20} /> : <Menu size={20} />}
            </button>
          </div>
        </div>
      </header>

      <main>

        {/* 01 — HERO */}

        <section className="landing-hero" id="product">

          <div className="hero-copy animate-enter">
            <h1>
              From raw data to
              <br />
              <span>enterprise intelligence.</span>
            </h1>

            <p>
              One platform. Every layer of data.
            </p>

            <Link className="landing-button" to="/workspace">
              Launch workspace <ArrowUpRight size={17} />
            </Link>
          </div>

          {/* 02 — MAIN PRODUCT SHOWCASE */}

          <div className="hero-showcase animate-enter">
            <div className="hero-product-mask">
              <DashboardPreview
                metric={data.metric}
                sales={data.sales}
                logistics={data.logistics}
              />
            </div>

            {data.error && (
              <p role="alert" className="landing-data-error">
                Analytical data could not be loaded.
              </p>
            )}
          </div>

        </section>

        {/* 03 — TECHNOLOGY STRIP */}

        <section className="technology-section landing-container">
          <Reveal>
            <p className="eyebrow">BUILT WITH</p>

            <div className="technology-strip">
              {[
                'Python',
                'PostgreSQL',
                'dbt',
                'Power BI',
                'DuckDB',
                'React',
              ].map(name => (
                <span key={name}>{name}</span>
              ))}
            </div>
          </Reveal>
        </section>

        {/* 04 — ARCHITECTURE */}

        <section id="architecture" className="landing-section landing-container">

          <Heading
            title="Built on a unified foundation."
            subtitle="Every layer. Connected."
          />

          <Reveal>
            <ArchitectureFlow />
          </Reveal>

          <Reveal>
            <div className="joined-grid three">
              <Showcase
                title="Sources"
                description="Historical retail and simulated operations."
                to="/workspace"
              >
                <SourceIllustration />
              </Showcase>

              <Showcase
                title="Warehouse"
                description="Structured and validated business data."
                to="/workspace"
              >
                <ModelIllustration />
              </Showcase>

              <Showcase
                title="Analytics marts"
                description="Business-ready intelligence."
                to="/workspace"
              >
                <MartsIllustration />
              </Showcase>
            </div>
          </Reveal>

        </section>

        {/* 05 — ANALYTICS WORKSPACE */}

        <section className="landing-section landing-container">

          <Heading
            title="Your data. Your questions."
            subtitle="Explore, query, and understand."
          />

          <Reveal>
            <div className="joined-grid two">
              <Showcase
                title="SQL workspace"
                description="Explore data through analytical queries."
                to="/workspace"
              >
                <SQLIllustration rows={data.sales} />
              </Showcase>

              <Showcase
                title="Data explorer"
                description="Discover every published dataset."
                to="/workspace"
              >
                <ExplorerIllustration catalog={data.catalog} />
              </Showcase>
            </div>
          </Reveal>

        </section>

        {/* 06 — QUALITY AND PERFORMANCE */}

        <section id="engineering" className="landing-section landing-container">

          <Heading
            title="Trust every result."
            subtitle="Validated. Measured. Optimized."
          />

          <Reveal>
            <div className="joined-grid two">
              <Showcase
                title="Data quality"
                description="Validation at every warehouse layer."
                to="/workspace"
              >
                <QualityIllustration />
              </Showcase>

              <Showcase
                title="Performance"
                description="Measured SQL optimization."
                to="/workspace"
              >
                <BenchmarkIllustration />
              </Showcase>
            </div>
          </Reveal>

        </section>

        {/* 07 — PIPELINE AND REPLAY */}

        <section className="landing-section landing-container">

          <Heading
            title="Follow every transformation."
            subtitle="From ingestion to intelligence."
          />

          <Reveal>
            <div className="joined-grid two">
              <Showcase
                title="Pipelines"
                description="Understand how data moves."
                to="/workspace"
              >
                <PipelineIllustration />
              </Showcase>

              <Showcase
                title="Historical replay"
                description="Explore how data changes over time."
                to="/workspace"
              >
                <ReplayIllustration />
              </Showcase>
            </div>
          </Reveal>

        </section>

        {/* 08 — FINAL CALL TO ACTION */}

        <section className="landing-final">
          <Reveal>
            <h2>Intelligence starts here.</h2>
            <Link className="landing-button" to="/workspace">
              Explore NexusDW <ArrowUpRight size={17} />
            </Link>
          </Reveal>
        </section>

      </main>

      <footer className="landing-footer landing-container">
        <Wordmark />
        <span>Enterprise Data Warehouse</span>
        <a href={REPO} target="_blank" rel="noreferrer">
          GitHub <ArrowUpRight size={14} />
        </a>
      </footer>

    </div>
  )
}
""")

# ==================================================
# INITIAL WORKSPACE ENTRY
# Full functional modules follow in the next block.
# ==================================================

write("src/pages/Workspace.tsx", r"""
import { Link } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'

import Wordmark from '../components/ui/Wordmark'
import ThemeToggle from '../components/ui/ThemeToggle'
import MetricCard from '../components/ui/MetricCard'
import { useWarehouseData } from '../hooks/useWarehouseData'

import {
  SalesChart,
  DeliveryChart,
  number,
  money,
} from '../components/landing/Illustrations'

export default function Workspace() {
  const data = useWarehouseData()

  const metrics = [
    ['Gross sales', money(data.metric('retail_gross_sales'))],
    ['Sales orders', number(data.metric('retail_sales_orders'))],
    ['Closing inventory', number(data.metric('inventory_closing_units'))],
    ['Shipments', number(data.metric('logistics_completed_shipments'))],
  ]

  return (
    <div className="workspace-entry">

      <header className="workspace-entry-nav">
        <Link to="/" aria-label="NexusDW home">
          <Wordmark />
        </Link>

        <div className="flex items-center gap-4">
          <Link to="/" className="flex items-center gap-2 text-sm">
            <ArrowLeft size={16} /> Home
          </Link>
          <ThemeToggle />
        </div>
      </header>

      <main className="workspace-entry-main">
        <h1>Enterprise overview</h1>
        <p className="text-muted">
          Historical retail and simulated operations
        </p>

        {data.error && <p role="alert">{data.error}</p>}

        {data.loading && <p>Loading analytical data...</p>}

        <div className="workspace-metrics">
          {metrics.map(([label, value]) => (
            <MetricCard
              key={label}
              label={label}
              value={value}
            />
          ))}
        </div>

        <div className="workspace-charts">
          <div className="ui-card">
            <h3>Monthly sales</h3>
            <SalesChart rows={data.sales} />
          </div>

          <div className="ui-card">
            <h3>Delivery performance</h3>
            <DeliveryChart rows={data.logistics} />
          </div>
        </div>

        <p className="workspace-notice">
          Historical data · Simulated operational records ·
          Not a live business system
        </p>
      </main>
    </div>
  )
}
""")

# ==================================================
# LANDING PAGE STYLE
# Continuous backgrounds, generous spacing,
# no borders between major sections.
# ==================================================

write("src/styles/landing.css", r"""
.landing-page {
  overflow: clip;
  background: var(--background);
  color: var(--foreground);
}

.landing-container {
  width: min(calc(100% - 96px), 1440px);
  margin-inline: auto;
}

.landing-navbar {
  position: sticky;
  top: 0;
  z-index: 100;
  background: var(--background);
}

.landing-nav-inner {
  width: min(calc(100% - 96px), 1440px);
  margin-inline: auto;
  min-height: 76px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 32px;
}

.landing-nav-inner .nexus-wordmark {
  width: 148px;
}

.landing-nav-links,
.landing-nav-actions {
  display: flex;
  align-items: center;
  gap: 28px;
}

.landing-nav-links {
  color: var(--text-secondary);
  font-size: 13px;
}

.landing-nav-links a:hover {
  color: var(--foreground);
}

.landing-nav-actions {
  gap: 16px;
}

.landing-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  border-radius: 999px;
  padding: 13px 22px;
  font-weight: 500;
  font-size: 14px;
  background: var(--foreground);
  color: var(--background);
  transition: transform 200ms, opacity 200ms;
}

.landing-button.small {
  padding: 9px 16px;
  font-size: 12px;
}

.landing-button:hover {
  opacity: .85;
  transform: translateY(-2px);
}

.mobile-menu-button {
  display: none;
}

/* HERO */

.hero-copy {
  padding: 155px 24px 125px;
  text-align: center;
}

.hero-copy h1 {
  margin: 0;
  font-size: clamp(44px, 6vw, 86px);
  font-weight: 550;
  line-height: 1.045;
  letter-spacing: -.065em;
}

.hero-copy h1 span {
  color: var(--text-secondary);
}

.hero-copy p {
  color: var(--text-secondary);
  font-size: clamp(15px, 1.5vw, 19px);
  margin: 28px 0 38px;
}

.hero-showcase {
  width: min(calc(100% - 64px), 1460px);
  margin-inline: auto;
}

.hero-product-mask {
  height: clamp(370px, 49vw, 690px);
  overflow: hidden;
  mask-image: linear-gradient(
    to bottom,
    #000 0%,
    #000 52%,
    transparent 100%
  );
}

.hero-dashboard {
  display: grid;
  grid-template-columns: 200px 1fr;
  min-width: 850px;
  min-height: 690px;
  border: 1px solid var(--border-strong);
  border-radius: 16px;
  background: var(--surface);
  overflow: hidden;
  box-shadow: 0 0 70px rgba(128,128,128,.045);
}

.preview-sidebar {
  border-right: 1px solid var(--border);
  padding: 26px 14px;
}

.preview-sidebar .nexus-wordmark {
  width: 126px;
  margin: 0 8px 30px;
}

.preview-search {
  display: flex;
  align-items: center;
  gap: 9px;
  color: var(--text-muted);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 9px;
  font-size: 12px;
  margin-bottom: 18px;
}

.preview-nav {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 11px 9px;
  font-size: 12px;
  color: var(--text-secondary);
}

.preview-nav.selected {
  background: var(--surface-active);
  color: var(--foreground);
  border-radius: 6px;
}

.preview-main {
  min-width: 0;
}

.preview-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 17px 24px;
  border-bottom: 1px solid var(--border);
  color: var(--text-muted);
}

.preview-toolbar span {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 12px;
}

.preview-content {
  padding: 34px;
}

.preview-content h3 {
  font-size: 29px;
  letter-spacing: -.045em;
  font-weight: 550;
}

.preview-content > p {
  color: var(--text-muted);
  font-size: 13px;
  margin: 5px 0 28px;
}

.preview-metrics {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.preview-metric {
  padding: 20px;
  border: 1px solid var(--border);
  border-radius: 8px;
  min-width: 0;
}

.preview-metric small {
  display: block;
  color: var(--text-muted);
  margin-bottom: 13px;
}

.preview-metric strong {
  display: block;
  font-weight: 550;
  letter-spacing: -.045em;
  font-size: clamp(23px, 2.5vw, 36px);
  font-variant-numeric: tabular-nums;
}

.preview-chart-grid {
  margin-top: 16px;
  display: grid;
  grid-template-columns: minmax(0, 1.7fr) minmax(0, 1fr);
  gap: 16px;
}

.preview-panel {
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 20px;
  min-width: 0;
}

.preview-panel h4 {
  font-size: 14px;
  font-weight: 500;
  margin-bottom: 20px;
}

.nx-chart {
  width: 100%;
  height: 270px;
}

.delivery-chart {
  height: 220px;
  width: 100%;
  position: relative;
}

.delivery-center {
  position: absolute;
  inset: 0;
  pointer-events: none;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.delivery-center strong {
  font-size: 23px;
  font-weight: 600;
}

.delivery-center small {
  color: var(--text-muted);
}

.chart-legend {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 12px;
  font-size: 11px;
  color: var(--text-secondary);
}

.quality-strip {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 16px;
  font-size: 13px;
}

.quality-strip strong {
  margin-left: auto;
}

/* TECHNOLOGY STRIP */

.technology-section {
  padding-top: 36px;
  padding-bottom: 100px;
}

.eyebrow {
  font-family: var(--font-code);
  font-size: 11px;
  letter-spacing: .07em;
  color: var(--text-muted);
  margin-bottom: 40px;
}

.technology-strip {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 30px;
  flex-wrap: wrap;
}

.technology-strip span {
  font-size: clamp(21px, 2.5vw, 32px);
  font-weight: 600;
  letter-spacing: -.05em;
}

/* SEAMLESS PRODUCT SECTIONS */

.landing-section {
  padding-top: 145px;
  padding-bottom: 50px;
}

.landing-section-heading {
  margin-bottom: 72px;
}

.landing-section-heading h2,
.landing-section-heading p {
  margin: 0;
  font-size: clamp(29px, 3.7vw, 50px);
  line-height: 1.16;
  font-weight: 550;
  letter-spacing: -.05em;
}

.landing-section-heading p {
  color: var(--text-secondary);
}

/* ARCHITECTURE */

.architecture-visual {
  padding: 8px 0 18px;
}

.architecture-nodes {
  display: flex;
  align-items: center;
}

.architecture-item {
  display: flex;
  align-items: center;
  flex: 1;
  min-width: 0;
}

.architecture-node {
  flex: 1;
  min-width: 0;
  border: 1px solid var(--border);
  border-radius: 7px;
  padding: 23px 20px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.architecture-node svg {
  color: var(--text-secondary);
  margin-bottom: 5px;
}

.architecture-node span {
  font-size: 15px;
  font-weight: 500;
}

.architecture-node small {
  color: var(--text-muted);
  font-size: 10px;
}

.architecture-connector {
  width: 34px;
  height: 1px;
  position: relative;
  background: var(--border-strong);
}

.architecture-connector span {
  position: absolute;
  width: 5px;
  height: 5px;
  top: -2px;
  left: 0;
  border-radius: 50%;
  background: var(--foreground);
  animation: connector-move 2.6s linear infinite;
}

@keyframes connector-move {
  from { transform: translateX(0); opacity: 0; }
  20%, 80% { opacity: 1; }
  to { transform: translateX(29px); opacity: 0; }
}

.architecture-lines {
  width: 100%;
  height: 140px;
}

/* JOINED SHOWCASES */

.joined-grid {
  display: grid;
  border: 1px solid var(--border);
  border-radius: 9px;
  overflow: hidden;
}

.joined-grid.two {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.joined-grid.three {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.joined-panel {
  display: flex;
  flex-direction: column;
  min-width: 0;
  color: var(--foreground);
}

.joined-panel + .joined-panel {
  border-left: 1px solid var(--border);
}

.joined-art {
  position: relative;
  height: clamp(320px, 35vw, 480px);
  overflow: hidden;
  mask-image: linear-gradient(
    to bottom,
    #000 0%,
    #000 30%,
    rgba(0,0,0,.8) 52%,
    transparent 100%
  );
}

.joined-grid.three .joined-art {
  height: clamp(260px, 28vw, 390px);
}

.floating-ui {
  width: calc(100% - 70px);
  min-width: 250px;
  margin: 65px auto 0;
  padding: 22px;
  background: var(--surface);
  border: 1px solid var(--border-strong);
  border-radius: 12px;
  box-shadow: 0 15px 45px rgba(0,0,0,.08);
  transition:
    transform 650ms var(--ease-reveal),
    border-color 250ms;
}

.joined-panel:hover .floating-ui {
  transform: translateY(-8px);
  border-color: var(--text-muted);
}

.illustration-heading {
  display: flex;
  align-items: center;
  gap: 9px;
  padding-bottom: 16px;
  margin-bottom: 10px;
  border-bottom: 1px solid var(--border);
  font-size: 13px;
  font-weight: 500;
}

.illustration-row {
  display: flex;
  align-items: center;
  gap: 9px;
  min-height: 39px;
  color: var(--text-secondary);
  font-size: 12px;
}

.illustration-row strong {
  margin-left: auto;
  color: var(--foreground);
  font-weight: 500;
  font-variant-numeric: tabular-nums;
}

.illustration-row code {
  font-size: 10px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.floating-ui > small {
  display: block;
  margin-top: 18px;
  font-size: 11px;
  color: var(--text-muted);
}

.joined-caption {
  padding: 28px 32px 34px;
  margin-top: auto;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
}

.joined-caption p {
  font-size: clamp(15px, 1.4vw, 19px);
  line-height: 1.55;
  color: var(--text-secondary);
  max-width: 440px;
}

.joined-caption strong {
  color: var(--foreground);
  font-weight: 550;
}

.circle-arrow {
  flex-shrink: 0;
  width: 39px;
  height: 39px;
  border: 1px solid var(--border);
  border-radius: 50%;
  display: grid;
  place-items: center;
  transition: background 200ms, transform 200ms;
}

.joined-panel:hover .circle-arrow {
  background: var(--surface-hover);
  transform: translateX(3px);
}

.sql-illustration pre {
  font-size: 12px;
  line-height: 1.9;
  padding: 15px 0;
  color: var(--text-secondary);
  overflow-x: auto;
}

.illustration-table {
  overflow: hidden;
  border: 1px solid var(--border);
  border-radius: 5px;
}

.illustration-table table {
  width: 100%;
  border-collapse: collapse;
  font-size: 11px;
}

.illustration-table th,
.illustration-table td {
  text-align: left;
  padding: 9px;
  border-bottom: 1px solid var(--border);
}

.illustration-table th {
  font-weight: 500;
  background: var(--surface-secondary);
}

.illustration-big {
  font-size: 44px;
  letter-spacing: -.06em;
  font-weight: 550;
}

.benchmark-chart {
  height: 100px;
  margin-top: 12px;
}

.replay-date {
  font-size: 23px;
  font-weight: 500;
  margin: 35px 0;
}

.replay-track {
  height: 5px;
  border-radius: 8px;
  background: var(--border);
}

.replay-track div {
  height: 100%;
  width: 35%;
  border-radius: inherit;
  background: var(--foreground);
  animation: replay-motion 7s ease-in-out infinite alternate;
}

@keyframes replay-motion {
  from { width: 5%; }
  to { width: 95%; }
}

.replay-labels {
  display: flex;
  justify-content: space-between;
  margin-top: 15px;
  color: var(--text-muted);
  font-size: 11px;
}

/* FINAL CTA */

.landing-final {
  padding: 175px 24px 145px;
  text-align: center;
}

.landing-final h2 {
  font-size: clamp(38px, 5vw, 70px);
  font-weight: 550;
  letter-spacing: -.06em;
  margin-bottom: 35px;
}

.landing-footer {
  padding-top: 30px;
  padding-bottom: 55px;
  display: flex;
  align-items: center;
  gap: 30px;
  color: var(--text-muted);
  font-size: 12px;
}

.landing-footer a {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 7px;
}

.landing-data-error,
.workspace-notice {
  color: var(--text-secondary);
  font-size: 12px;
}

/* INITIAL WORKSPACE */

.workspace-entry-nav {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24px 40px;
  border-bottom: 1px solid var(--border);
}

.workspace-entry-main {
  padding: 48px;
  max-width: 1600px;
  margin-inline: auto;
}

.workspace-entry-main h1 {
  font-size: 32px;
  font-weight: 550;
  letter-spacing: -.04em;
}

.workspace-metrics {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin: 35px 0 20px;
}

.workspace-charts {
  display: grid;
  grid-template-columns: minmax(0, 1.7fr) minmax(0, 1fr);
  gap: 16px;
}

.workspace-charts h3 {
  font-weight: 500;
  margin-bottom: 20px;
}

.workspace-notice {
  margin-top: 30px;
}

.empty-chart {
  min-height: 180px;
  display: grid;
  place-items: center;
  color: var(--text-muted);
}

/* RESPONSIVE */

@media (max-width: 1000px) {
  .landing-container,
  .landing-nav-inner {
    width: calc(100% - 48px);
  }

  .landing-section {
    padding-top: 100px;
  }

  .landing-nav-links {
    gap: 16px;
  }

  .hero-dashboard {
    grid-template-columns: 160px 1fr;
  }

  .hero-copy {
    padding-top: 120px;
    padding-bottom: 95px;
  }

  .workspace-metrics {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 720px) {
  .landing-container,
  .landing-nav-inner {
    width: calc(100% - 36px);
  }

  .landing-nav-inner {
    gap: 10px;
    min-height: 65px;
  }

  .landing-nav-inner .nexus-wordmark {
    width: 110px;
  }

  .mobile-menu-button {
    display: block;
  }

  .github-link {
    display: none;
  }

  .landing-nav-actions {
    gap: 7px;
  }

  .landing-nav-links {
    display: none;
    position: absolute;
    top: 65px;
    left: 0;
    right: 0;
    padding: 25px;
    background: var(--background);
  }

  .landing-nav-links.open {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
  }

  .hero-copy {
    padding: 95px 18px 70px;
  }

  .hero-copy h1 {
    font-size: clamp(37px, 8vw, 56px);
  }

  .hero-showcase {
    width: calc(100% - 28px);
  }

  .hero-product-mask {
    height: 430px;
  }

  .hero-dashboard {
    transform: scale(.65);
    transform-origin: top left;
    min-width: 850px;
  }

  .technology-section {
    padding-bottom: 40px;
  }

  .technology-strip {
    justify-content: flex-start;
    gap: 20px 30px;
  }

  .landing-section {
    padding: 90px 0 15px;
  }

  .landing-section-heading {
    margin-bottom: 38px;
  }

  .joined-grid.two,
  .joined-grid.three {
    grid-template-columns: 1fr;
  }

  .joined-panel + .joined-panel {
    border-left: 0;
    border-top: 1px solid var(--border);
  }

  .joined-art,
  .joined-grid.three .joined-art {
    height: 300px;
  }

  .floating-ui {
    width: calc(100% - 45px);
    margin-top: 35px;
  }

  .joined-caption {
    padding: 22px;
  }

  .architecture-nodes {
    flex-direction: column;
    gap: 16px;
  }

  .architecture-item {
    width: 100%;
  }

  .architecture-connector,
  .architecture-lines {
    display: none;
  }

  .architecture-node {
    padding: 18px;
  }

  .landing-final {
    padding: 110px 20px;
  }

  .landing-footer {
    flex-wrap: wrap;
    gap: 15px;
  }

  .workspace-entry-nav {
    padding: 20px;
  }

  .workspace-entry-main {
    padding: 25px 18px;
  }

  .workspace-charts {
    grid-template-columns: 1fr;
  }

  .workspace-metrics .metric-value {
    font-size: 24px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .architecture-connector span,
  .replay-track div {
    animation: none;
  }
}
""")

# ==================================================
# APPLICATION ROUTING
# ==================================================

write("src/App.tsx", r"""
import { useEffect } from 'react'
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  useLocation,
} from 'react-router-dom'

import LandingPage from './pages/LandingPage'
import Workspace from './pages/Workspace'
import DesignPreview from './pages/DesignPreview'
import './styles/landing.css'

function ScrollReset() {
  const { pathname } = useLocation()

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'instant' })
  }, [pathname])

  return null
}

export default function App() {
  return (
    <BrowserRouter>
      <ScrollReset />

      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/workspace/*" element={<Workspace />} />
        <Route path="/design-preview" element={<DesignPreview />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
""")

print("=" * 75)
print("NEXUSDW LANDING PAGE GENERATED")
print("=" * 75)
print("Main hero showcase: CREATED")
print("Technology strip: CREATED")
print("Warehouse architecture: CREATED")
print("SQL and explorer showcase: CREATED")
print("Quality and performance showcase: CREATED")
print("Pipeline and replay showcase: CREATED")
print("Seamless section spacing: APPLIED")
print("Dual themes: PRESERVED")
print("Custom typography logo: PRESERVED")
print("Analytical datasets: PRESERVED")
print("Real sales and delivery charts: CONNECTED")
print(f"Source backup: {BACKUP}")
