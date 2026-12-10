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
