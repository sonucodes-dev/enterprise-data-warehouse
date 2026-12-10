from pathlib import Path
from datetime import datetime
import shutil
import json

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "apps/web"
SRC = WEB / "src"

BACKUP = (
    ROOT / "data/processed/web_source_backups"
    / ("analytics_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
)

shutil.copytree(SRC, BACKUP)

def write(relative, content):
    path = SRC / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")
    print(f"CREATED: {relative}")

print("=" * 80)
print("NEXUSDW BUSINESS INTELLIGENCE ENGINE")
print("=" * 80)

# ==========================================================
# 246 - SHARED ANALYTICAL DATA ENGINE
# ==========================================================

write("hooks/useDatasets.ts", r"""
import { useEffect, useState } from 'react'
import { loadCatalog, loadDataset } from '../lib/data'
import type { Catalog, DataRow } from '../types/catalog'

const cache = new Map<string, Promise<DataRow[]>>()

let catalogPromise: Promise<Catalog> | undefined

function getCatalog() {
  if (!catalogPromise) {
    catalogPromise = loadCatalog().catch(error => {
      catalogPromise = undefined
      throw error
    })
  }

  return catalogPromise
}

async function getDataset(
  catalog: Catalog,
  name: string,
) {
  let pending = cache.get(name)

  if (!pending) {
    pending = loadDataset(catalog, name).catch(error => {
      cache.delete(name)
      throw error
    })

    cache.set(name, pending)
  }

  return pending
}

export function useDatasets(names: string[]) {
  const key = JSON.stringify(names)

  const [data, setData] = useState<
    Record<string, DataRow[]>
  >({})

  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true

    setLoading(true)
    setError('')
    setData({})

    async function initialize() {
      try {
        const catalog = await getCatalog()

        const entries = await Promise.all(
          (JSON.parse(key) as string[]).map(
            async name => [
              name,
              await getDataset(catalog, name),
            ] as const
          )
        )

        if (active) {
          setData(Object.fromEntries(entries))
          setLoading(false)
        }
      } catch (e) {
        if (active) {
          setError(
            e instanceof Error ? e.message : String(e)
          )
          setLoading(false)
        }
      }
    }

    void initialize()

    return () => {
      active = false
    }
  }, [key, attempt])

  return {
    data,
    loading,
    error,
    retry: () => setAttempt(value => value + 1),
    rows: (name: string) => data[name] ?? [],
  }
}
""")

# ==========================================================
# 247 - METRIC UTILITIES
# ==========================================================

write("lib/analytics.ts", r"""
import type { DataRow } from '../types/catalog'

export type Format =
  | 'number'
  | 'currency'
  | 'percent'
  | 'decimal'

export function numeric(value: unknown): number {
  if (value === null || value === undefined || value === '') {
    return NaN
  }

  const number = Number(value)

  return Number.isFinite(number) ? number : NaN
}

export function sum(rows: DataRow[], field: string) {
  const values = rows
    .map(row => numeric(row[field]))
    .filter(Number.isFinite)

  return values.length
    ? values.reduce((a, b) => a + b, 0)
    : NaN
}

export function ratio(
  numerator: number,
  denominator: number,
) {
  return Number.isFinite(numerator)
    && Number.isFinite(denominator)
    && denominator !== 0
      ? numerator / denominator * 100
      : NaN
}

export function format(
  value: number,
  kind: Format = 'number',
  compact = false,
): string {
  if (!Number.isFinite(value)) return '—'

  if (kind === 'percent') {
    return new Intl.NumberFormat('en-GB', {
      maximumFractionDigits: 2,
    }).format(value) + '%'
  }

  return new Intl.NumberFormat('en-GB', {
    ...(kind === 'currency'
      ? { style: 'currency', currency: 'GBP' }
      : {}),
    notation: compact ? 'compact' : 'standard',
    maximumFractionDigits:
      kind === 'number' && !compact ? 0 : 2,
  }).format(value)
}

export function monthFilter(
  rows: DataRow[],
  start: string,
  end: string,
) {
  return rows.filter(row => {
    const month = String(row.year_month)

    return (!start || month >= start)
      && (!end || month <= end)
  })
}

export function uniqueValues(
  rows: DataRow[],
  column: string,
) {
  return [...new Set(
    rows
      .map(row => String(row[column] ?? ''))
      .filter(Boolean)
  )].sort()
}

export function ranked(
  rows: DataRow[],
  field: string,
  limit = 10,
) {
  return [...rows]
    .filter(row => Number.isFinite(numeric(row[field])))
    .sort((a, b) =>
      numeric(b[field]) - numeric(a[field])
    )
    .slice(0, limit)
}

export function aggregateBy(
  rows: DataRow[],
  dimension: string,
  fields: string[],
): DataRow[] {
  const groups = new Map<string, DataRow[]>()

  for (const row of rows) {
    const key = String(row[dimension] ?? 'Unknown')
    const list = groups.get(key) ?? []

    list.push(row)
    groups.set(key, list)
  }

  return [...groups.entries()].map(([key, values]) => ({
    [dimension]: key,
    ...Object.fromEntries(
      fields.map(field => [
        field,
        Number.isFinite(sum(values, field))
          ? sum(values, field)
          : null,
      ])
    ),
  }))
}

export function downloadCsv(
  rows: DataRow[],
  columns: string[],
  filename: string,
) {
  function cell(value: unknown) {
    let raw = String(value ?? '')

    // Prevent spreadsheet formula injection.
    if (
      typeof value === 'string'
      && /^[=+\-@\t\r]/.test(raw)
    ) {
      if (!/^-?\d+(\.\d+)?$/.test(raw)) {
        raw = "'" + raw
      }
    }

    return '"' + raw.replace(/"/g, '""') + '"'
  }

  const csv = [
    columns.map(cell).join(','),
    ...rows.map(row =>
      columns.map(column => cell(row[column])).join(',')
    ),
  ].join('\r\n')

  const blob = new Blob(
    ['\uFEFF', csv],
    { type: 'text/csv;charset=utf-8' }
  )

  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')

  anchor.href = url
  anchor.download = filename
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()

  window.setTimeout(
    () => URL.revokeObjectURL(url),
    1000,
  )
}
""")

# ==========================================================
# 248 - FILTER COMPONENT
# ==========================================================

write("components/filters/AnalyticsFilters.tsx", r"""
import { RotateCcw } from 'lucide-react'

interface Props {
  months: string[]
  start: string
  end: string
  setStart: (value: string) => void
  setEnd: (value: string) => void
}

export default function AnalyticsFilters({
  months,
  start,
  end,
  setStart,
  setEnd,
}: Props) {
  return (
    <div className="bi-filters">
      <div className="bi-filter-label">
        Reporting period
      </div>

      <label>
        <span>From</span>

        <select
          value={start}
          onChange={event => {
            const next = event.target.value
            setStart(next)

            if (end && next > end) {
              setEnd(next)
            }
          }}
        >
          <option value="">All months</option>

          {months.map(month => (
            <option key={month}>{month}</option>
          ))}
        </select>
      </label>

      <label>
        <span>To</span>

        <select
          value={end}
          onChange={event => {
            const next = event.target.value
            setEnd(next)

            if (start && next && next < start) {
              setStart(next)
            }
          }}
        >
          <option value="">All months</option>

          {months.map(month => (
            <option key={month}>{month}</option>
          ))}
        </select>
      </label>

      <button
        className="bi-control"
        onClick={() => {
          setStart('')
          setEnd('')
        }}
      >
        <RotateCcw size={14} />
        Reset
      </button>
    </div>
  )
}
""")

# ==========================================================
# 249 - REUSABLE CHART ENGINE
# ==========================================================

write("components/charts/BusinessChart.tsx", r"""
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts'

import type { DataRow } from '../../types/catalog'

import {
  format,
  numeric,
  type Format,
} from '../../lib/analytics'

export interface Series {
  field: string
  label: string
  color: string
}

interface Props {
  rows: DataRow[]
  category: string
  series: Series[]
  kind?: 'line' | 'bar' | 'horizontal' | 'donut'
  valueFormat?: Format
  categoryColors?: Record<string, string>
}

export default function BusinessChart({
  rows,
  category,
  series,
  kind = 'line',
  valueFormat = 'number',
  categoryColors = {},
}: Props) {
  const data = rows.map(row => ({
    category: String(row[category] ?? 'Unknown'),
    ...Object.fromEntries(
      series.map(item => [
        item.field,
        Number.isFinite(numeric(row[item.field]))
          ? numeric(row[item.field])
          : null,
      ])
    ),
  }))

  const valid = data.some(row =>
    series.some(item =>
      typeof row[item.field as keyof typeof row] === 'number'
    )
  )

  if (!data.length || !valid) {
    return (
      <div className="bi-chart-empty">
        No data available for this selection.
      </div>
    )
  }

  const horizontal = kind === 'horizontal'

  const tick = {
    fontSize: 11,
    fill: 'var(--text-muted)',
  }

  const tooltipStyle = {
    background: 'var(--surface)',
    border: '1px solid var(--border)',
    borderRadius: 8,
    color: 'var(--foreground)',
  }

  const tooltip = (
    <Tooltip
      formatter={value =>
        format(Number(value), valueFormat)
      }
      contentStyle={tooltipStyle}
      labelStyle={{ color: 'var(--foreground)' }}
      itemStyle={{ color: 'var(--foreground)' }}
    />
  )

  const legend = (
    <div className="workspace-chart-legend">
      {series.map(item => (
        <span key={item.field}>
          <i style={{ background: item.color }} />
          {item.label}
        </span>
      ))}
    </div>
  )

  if (kind === 'donut') {
    const field = series[0].field

    const pieData = rows
      .map(row => ({
        name: String(row[category]),
        value: numeric(row[field]),
      }))
      .filter(row =>
        Number.isFinite(row.value) && row.value >= 0
      )

    const total = pieData.reduce(
      (result, row) => result + row.value, 0
    )

    if (!total) {
      return (
        <div className="bi-chart-empty">
          No positive values to display.
        </div>
      )
    }

    const palette = [
      'var(--chart-primary)',
      'var(--chart-secondary)',
      'var(--chart-tertiary)',
      'var(--chart-warning)',
      'var(--chart-negative)',
      'var(--chart-neutral)',
    ]

    return (
      <>
        <div className="workspace-chart bi-donut">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={pieData}
                dataKey="value"
                nameKey="name"
                innerRadius="65%"
                outerRadius="88%"
                stroke="none"
                isAnimationActive={false}
              >
                {pieData.map((row, index) => (
                  <Cell
                    key={row.name}
                    fill={
                      categoryColors[row.name]
                      ?? palette[index % palette.length]
                    }
                  />
                ))}
              </Pie>

              {tooltip}
            </PieChart>
          </ResponsiveContainer>

          <div className="bi-donut-center">
            <strong>
              {format(total, valueFormat, true)}
            </strong>
            <small>Total</small>
          </div>
        </div>

        <div className="bi-donut-legend">
          {pieData.map((row, index) => (
            <div key={row.name}>
              <i style={{
                background:
                  categoryColors[row.name]
                  ?? palette[index % palette.length],
              }} />

              <span>
                {row.name.replaceAll('_', ' ')}
              </span>

              <strong>
                {(row.value / total * 100).toFixed(1)}%
              </strong>
            </div>
          ))}
        </div>
      </>
    )
  }

  return (
    <>
      {legend}

      <div className="workspace-chart bi-chart">
        <ResponsiveContainer width="100%" height="100%">
          {kind === 'line' ? (
            <LineChart
              data={data}
              margin={{ top: 8, right: 12, bottom: 5, left: 0 }}
            >
              <CartesianGrid
                vertical={false}
                stroke="var(--chart-grid)"
                strokeDasharray="3 5"
              />

              <XAxis
                dataKey="category"
                tick={tick}
                axisLine={false}
                tickLine={false}
                minTickGap={28}
              />

              <YAxis
                tick={tick}
                axisLine={false}
                tickLine={false}
                width={72}
                tickFormatter={value =>
                  format(value, valueFormat, true)
                }
              />

              {tooltip}

              {series.map(item => (
                <Line
                  key={item.field}
                  type="linear"
                  dataKey={item.field}
                  name={item.label}
                  stroke={item.color}
                  strokeWidth={2.2}
                  dot={false}
                  connectNulls={false}
                  isAnimationActive={false}
                />
              ))}
            </LineChart>
          ) : (
            <BarChart
              data={data}
              layout={horizontal ? 'vertical' : 'horizontal'}
              margin={{ top: 8, right: 12, bottom: 5, left: 0 }}
            >
              <CartesianGrid
                horizontal={!horizontal}
                vertical={horizontal}
                stroke="var(--chart-grid)"
                strokeDasharray="3 5"
              />

              {horizontal ? (
                <>
                  <XAxis
                    type="number"
                    tick={tick}
                    axisLine={false}
                    tickLine={false}
                    tickFormatter={value =>
                      format(value, valueFormat, true)
                    }
                  />

                  <YAxis
                    type="category"
                    dataKey="category"
                    width={105}
                    tick={tick}
                    axisLine={false}
                    tickLine={false}
                  />
                </>
              ) : (
                <>
                  <XAxis
                    dataKey="category"
                    tick={tick}
                    axisLine={false}
                    tickLine={false}
                    minTickGap={25}
                  />

                  <YAxis
                    tick={tick}
                    axisLine={false}
                    tickLine={false}
                    width={72}
                    tickFormatter={value =>
                      format(value, valueFormat, true)
                    }
                  />
                </>
              )}

              {tooltip}

              {series.map(item => (
                <Bar
                  key={item.field}
                  dataKey={item.field}
                  name={item.label}
                  fill={item.color}
                  radius={3}
                  maxBarSize={42}
                  isAnimationActive={false}
                >
                  {data.map((row, index) => (
                    <Cell
                      key={index}
                      fill={
                        categoryColors[row.category]
                        ?? item.color
                      }
                    />
                  ))}
                </Bar>
              ))}
            </BarChart>
          )}
        </ResponsiveContainer>
      </div>
    </>
  )
}
""")

# ==========================================================
# 250 - SEARCHABLE, SORTABLE DATA TABLE
# ==========================================================

write("components/ui/AnalyticsTable.tsx", r"""
import { useEffect, useMemo, useState } from 'react'

import {
  Search,
  Download,
  ChevronLeft,
  ChevronRight,
  ArrowUpDown,
} from 'lucide-react'

import type { DataRow } from '../../types/catalog'

import {
  downloadCsv,
  numeric,
  format,
  type Format,
} from '../../lib/analytics'

export interface TableColumn {
  key: string
  label: string
  format?: Format
}

interface Props {
  title: string
  rows: DataRow[]
  columns: TableColumn[]
  filename: string
  note?: string
}

export default function AnalyticsTable({
  title,
  rows,
  columns,
  filename,
  note,
}: Props) {
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(0)
  const [sortKey, setSortKey] = useState('')
  const [descending, setDescending] = useState(true)

  const pageSize = 12

  const filtered = useMemo(() => {
    const term = query.trim().toLowerCase()

    const result = rows.filter(row =>
      columns.some(column =>
        String(row[column.key] ?? '')
          .toLowerCase().includes(term)
      )
    )

    if (sortKey) {
      result.sort((a, b) => {
        const x = a[sortKey]
        const y = b[sortKey]

        const nx = numeric(x)
        const ny = numeric(y)

        const comparison =
          Number.isFinite(nx) && Number.isFinite(ny)
            ? nx - ny
            : String(x ?? '').localeCompare(String(y ?? ''))

        return descending ? -comparison : comparison
      })
    }

    return result
  }, [rows, columns, query, sortKey, descending])

  const pages = Math.max(
    1, Math.ceil(filtered.length / pageSize)
  )

  const safePage = Math.min(page, pages - 1)

  useEffect(() => {
    setPage(0)
  }, [query, sortKey, descending])

  const visible = filtered.slice(
    safePage * pageSize,
    (safePage + 1) * pageSize,
  )

  return (
    <section className="bi-table-panel">
      <header className="bi-table-header">
        <div>
          <h2>{title}</h2>

          {note && <p>{note}</p>}
        </div>

        <div className="bi-table-actions">
          <label className="bi-table-search">
            <Search size={15} />

            <input
              value={query}
              onChange={event =>
                setQuery(event.target.value)
              }
              placeholder="Search records..."
              aria-label={'Search ' + title}
            />
          </label>

          <button
            className="bi-control"
            onClick={() => downloadCsv(
              filtered,
              columns.map(column => column.key),
              filename,
            )}
            disabled={!filtered.length}
          >
            <Download size={15} /> CSV
          </button>
        </div>
      </header>

      <div className="bi-table-scroll">
        <table>
          <thead>
            <tr>
              {columns.map(column => (
                <th key={column.key}>
                  <button
                    onClick={() => {
                      if (sortKey === column.key) {
                        setDescending(value => !value)
                      } else {
                        setSortKey(column.key)
                        setDescending(true)
                      }
                    }}
                  >
                    {column.label}
                    <ArrowUpDown size={11} />
                  </button>
                </th>
              ))}
            </tr>
          </thead>

          <tbody>
            {visible.map((row, index) => (
              <tr key={index}>
                {columns.map(column => (
                  <td key={column.key}>
                    {column.format
                      ? format(
                          numeric(row[column.key]),
                          column.format,
                        )
                      : String(row[column.key] ?? '—')}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>

        {!visible.length && (
          <div className="bi-chart-empty">
            No matching records.
          </div>
        )}
      </div>

      <footer className="bi-table-footer">
        <span>
          {filtered.length
            ? safePage * pageSize + 1
            : 0}
          {' – '}
          {Math.min(
            (safePage + 1) * pageSize,
            filtered.length,
          )}
          {' of '}
          {filtered.length.toLocaleString('en-GB')}
        </span>

        <div>
          <button
            className="bi-control"
            disabled={safePage === 0}
            onClick={() => setPage(safePage - 1)}
            aria-label="Previous page"
          >
            <ChevronLeft size={16} />
          </button>

          <span>{safePage + 1} / {pages}</span>

          <button
            className="bi-control"
            disabled={safePage >= pages - 1}
            onClick={() => setPage(safePage + 1)}
            aria-label="Next page"
          >
            <ChevronRight size={16} />
          </button>
        </div>
      </footer>
    </section>
  )
}
""")

# ==========================================================
# 251-255 - BUSINESS ANALYTICS CONFIGURATION
# ==========================================================

write("features/analytics/businessConfig.ts", r"""
import type { DataRow } from '../../types/catalog'
import type { Format } from '../../lib/analytics'
import type { Series } from '../../components/charts/BusinessChart'
import type { TableColumn } from '../../components/ui/AnalyticsTable'

import {
  sum,
  ratio,
  ranked,
  aggregateBy,
  numeric,
} from '../../lib/analytics'

type DatasetMap = Record<string, DataRow[]>

export interface Metric {
  label: string
  value: number
  format: Format
  condition?: 'neutral' | 'positive' | 'negative' | 'warning'
  detail?: string
}

export interface ChartSpec {
  title: string
  dataset: string
  category: string
  series: Series[]
  kind: 'line' | 'bar' | 'horizontal' | 'donut'
  format: Format
  period?: boolean
  fullPeriod?: boolean
  limit?: number
  sort?: string
  categoryColors?: Record<string, string>
}

export interface TableSpec {
  title: string
  dataset: string
  columns: TableColumn[]
}

export interface BusinessConfig {
  title: string
  subtitle: string
  monthlyDataset: string
  datasets: string[]
  metrics: (monthly: DataRow[], all: DatasetMap) => Metric[]
  charts: ChartSpec[]
  tables: TableSpec[]
  disclosure: string
}

const blue = 'var(--chart-primary)'
const teal = 'var(--chart-secondary)'
const green = 'var(--chart-positive)'
const red = 'var(--chart-negative)'
const amber = 'var(--chart-warning)'
const purple = 'var(--chart-tertiary)'

const s = (
  field: string,
  label: string,
  color = blue,
): Series => ({ field, label, color })

const c = (
  key: string,
  label: string,
  format?: Format,
): TableColumn => ({ key, label, format })

const m = (
  label: string,
  value: number,
  format: Format,
  detail?: string,
): Metric => ({ label, value, format, detail })

function executive(all: DatasetMap, name: string) {
  return numeric(
    all.mart_executive_kpis?.find(
      row => row.metric_name === name
    )?.metric_value
  )
}

export const configs: Record<string, BusinessConfig> = {

  sales: {
    title: 'Sales',
    subtitle: 'Historical retail performance.',
    monthlyDataset: 'mart_sales_monthly',

    datasets: [
      'mart_sales_monthly',
      'mart_sales_country',
      'mart_sales_product',
      'mart_executive_kpis',
    ],

    metrics: (rows, all) => [
      m('Gross sales', sum(rows, 'gross_sales'), 'currency'),

      m(
        'Net merchandise sales',
        sum(rows, 'net_merchandise_sales'),
        'currency',
      ),

      {
        ...m(
          'Cancellation value',
          sum(rows, 'cancellation_value'),
          'currency',
        ),
        condition: 'negative',
      },

      m(
        'Known customers',
        executive(all, 'retail_known_customers'),
        'number',
        'Full-period distinct customers',
      ),
    ],

    charts: [
      {
        title: 'Sales over time',
        dataset: 'mart_sales_monthly',
        category: 'year_month',
        series: [
          s('gross_sales', 'Gross sales'),
          s('net_merchandise_sales', 'Net merchandise sales', teal),
        ],
        kind: 'line',
        format: 'currency',
        period: true,
      },
      {
        title: 'Top countries by sales',
        dataset: 'mart_sales_country',
        category: 'country_name',
        series: [s('gross_sales', 'Gross sales')],
        kind: 'horizontal',
        format: 'currency',
        limit: 8,
        sort: 'gross_sales',
        fullPeriod: true,
      },
      {
        title: 'Monthly sales orders',
        dataset: 'mart_sales_monthly',
        category: 'year_month',
        series: [s('sales_orders', 'Orders', purple)],
        kind: 'bar',
        format: 'number',
        period: true,
      },
      {
        title: 'Cancellation value',
        dataset: 'mart_sales_monthly',
        category: 'year_month',
        series: [s('cancellation_value', 'Cancellations', red)],
        kind: 'line',
        format: 'currency',
        period: true,
      },
    ],

    tables: [
      {
        title: 'Product performance',
        dataset: 'mart_sales_product',
        columns: [
          c('stock_code', 'Product'),
          c('product_description', 'Description'),
          c('sales_orders', 'Orders', 'number'),
          c('units_sold', 'Units', 'number'),
          c('gross_sales', 'Gross sales', 'currency'),
        ],
      },
      {
        title: 'Country performance',
        dataset: 'mart_sales_country',
        columns: [
          c('country_name', 'Country'),
          c('sales_orders', 'Orders', 'number'),
          c('known_customers', 'Customers', 'number'),
          c('gross_sales', 'Gross sales', 'currency'),
          c('average_order_value', 'Avg. order value', 'currency'),
        ],
      },
    ],

    disclosure:
      'Historical UCI retail data. December 2011 is a partial month. Distinct customers are not summed across months.',
  },

  inventory: {
    title: 'Inventory',
    subtitle: 'Stock and warehouse operations.',
    monthlyDataset: 'mart_inventory_monthly',

    datasets: [
      'mart_inventory_monthly',
      'mart_inventory_warehouse',
      'analytics_08_inventory_stock_alerts',
      'mart_executive_kpis',
    ],

    metrics: (rows, all) => [
      m(
        'Closing inventory',
        executive(all, 'inventory_closing_units'),
        'number',
        'Full-period stock balance',
      ),
      m(
        'Capacity utilization',
        executive(all, 'inventory_capacity_utilization'),
        'percent',
        'Full-period warehouse snapshot',
      ),
      m(
        'Inventory movements',
        sum(rows, 'movement_count'),
        'number',
      ),
      {
        ...m('Damage value', sum(rows, 'damage_value'), 'currency'),
        condition: 'negative',
      },
    ],

    charts: [
      {
        title: 'Monthly stock movement',
        dataset: 'derived_inventory_monthly',
        category: 'year_month',
        series: [
          s('inbound_quantity', 'Inbound', teal),
          s('outbound_quantity', 'Outbound', purple),
        ],
        kind: 'line',
        format: 'number',
        period: true,
      },
      {
        title: 'Closing stock by warehouse',
        dataset: 'mart_inventory_warehouse',
        category: 'warehouse_id',
        series: [s('closing_quantity', 'Stock', teal)],
        kind: 'bar',
        format: 'number',
        fullPeriod: true,
      },
      {
        title: 'Capacity utilization',
        dataset: 'mart_inventory_warehouse',
        category: 'warehouse_id',
        series: [
          s('capacity_utilization_pct', 'Utilization', blue),
        ],
        kind: 'horizontal',
        format: 'percent',
        fullPeriod: true,
      },
      {
        title: 'Inventory damage',
        dataset: 'derived_inventory_monthly',
        category: 'year_month',
        series: [s('damage_value', 'Damage', red)],
        kind: 'line',
        format: 'currency',
        period: true,
      },
    ],

    tables: [
      {
        title: 'Warehouse balances',
        dataset: 'mart_inventory_warehouse',
        columns: [
          c('warehouse_id', 'Warehouse'),
          c('city', 'City'),
          c('capacity', 'Capacity', 'number'),
          c('closing_quantity', 'Closing stock', 'number'),
          c('zero_stock_products', 'Zero-stock products', 'number'),
          c('capacity_utilization_pct', 'Utilization', 'percent'),
        ],
      },
    ],

    disclosure:
      'Simulated inventory data. Closing inventory and capacity figures represent the full-period stock snapshot, not historical as-of-date balances.',
  },

  logistics: {
    title: 'Logistics',
    subtitle: 'Shipments and delivery reliability.',
    monthlyDataset: 'mart_logistics_monthly',

    datasets: [
      'mart_logistics_monthly',
      'mart_logistics_carrier',
      'mart_logistics_country',
    ],

    metrics: rows => [
      m('Completed shipments', sum(rows, 'shipments'), 'number'),

      m(
        'On-time delivery',
        ratio(
          sum(rows, 'on_time_shipments'),
          sum(rows, 'shipments'),
        ),
        'percent',
      ),

      {
        ...m('Late shipments', sum(rows, 'late_shipments'), 'number'),
        condition: 'negative',
      },

      m('Shipping cost', sum(rows, 'shipping_cost'), 'currency'),
    ],

    charts: [
      {
        title: 'Monthly delivery outcomes',
        dataset: 'mart_logistics_monthly',
        category: 'year_month',
        series: [
          s('on_time_shipments', 'On time', green),
          s('late_shipments', 'Late', red),
        ],
        kind: 'bar',
        format: 'number',
        period: true,
      },
      {
        title: 'Delivery status',
        dataset: 'derived_delivery_status',
        category: 'status',
        series: [s('shipments', 'Shipments')],
        kind: 'donut',
        format: 'number',
        categoryColors: {
          'On time': green,
          'Late': red,
        },
      },
      {
        title: 'Carrier reliability',
        dataset: 'mart_logistics_carrier',
        category: 'carrier_id',
        series: [s('on_time_rate_pct', 'On-time delivery', teal)],
        kind: 'horizontal',
        format: 'percent',
        fullPeriod: true,
        sort: 'on_time_rate_pct',
        limit: 10,
      },
      {
        title: 'Monthly shipping cost',
        dataset: 'mart_logistics_monthly',
        category: 'year_month',
        series: [s('shipping_cost', 'Cost')],
        kind: 'line',
        format: 'currency',
        period: true,
      },
    ],

    tables: [
      {
        title: 'Carrier performance',
        dataset: 'mart_logistics_carrier',
        columns: [
          c('carrier_name', 'Carrier'),
          c('transport_mode', 'Transport'),
          c('shipments', 'Shipments', 'number'),
          c('on_time_rate_pct', 'On time', 'percent'),
          c('average_delivery_hours', 'Avg. hours', 'decimal'),
          c('shipping_cost', 'Shipping cost', 'currency'),
        ],
      },
      {
        title: 'Destination performance',
        dataset: 'mart_logistics_country',
        columns: [
          c('destination_country', 'Country'),
          c('shipments', 'Shipments', 'number'),
          c('on_time_rate_pct', 'On time', 'percent'),
          c('shipping_cost', 'Cost', 'currency'),
        ],
      },
    ],

    disclosure:
      'Simulated shipments. On-time delivery is calculated as a weighted rate using shipment totals.',
  },

  finance: {
    title: 'Finance',
    subtitle: 'Simulated financial ledger.',
    monthlyDataset: 'mart_finance_monthly',

    datasets: [
      'mart_finance_monthly',
      'mart_finance_department',
    ],

    metrics: rows => {
      const balance = sum(rows, 'net_ledger_amount')

      return [
        m('Expenses', sum(rows, 'simulated_expenses'), 'currency'),

        m(
          'Other income',
          sum(rows, 'simulated_other_income'),
          'currency',
        ),

        {
          ...m(
            'Net ledger balance',
            balance,
            'currency',
            'Not business profit',
          ),
          condition:
            balance < 0 ? 'negative'
            : balance > 0 ? 'positive'
            : 'neutral',
        },

        m(
          'Transactions',
          sum(rows, 'transaction_count'),
          'number',
        ),
      ]
    },

    charts: [
      {
        title: 'Monthly expenses',
        dataset: 'mart_finance_monthly',
        category: 'year_month',
        series: [s('simulated_expenses', 'Expenses', amber)],
        kind: 'line',
        format: 'currency',
        period: true,
      },
      {
        title: 'Expense categories',
        dataset: 'mart_finance_department',
        category: 'transaction_type',
        series: [s('expense_amount', 'Expenses')],
        kind: 'donut',
        format: 'currency',
        fullPeriod: true,
      },
      {
        title: 'Monthly other income',
        dataset: 'mart_finance_monthly',
        category: 'year_month',
        series: [s('simulated_other_income', 'Income', green)],
        kind: 'line',
        format: 'currency',
        period: true,
      },
      {
        title: 'Net ledger balance',
        dataset: 'mart_finance_monthly',
        category: 'year_month',
        series: [s('net_ledger_amount', 'Balance', red)],
        kind: 'bar',
        format: 'currency',
        period: true,
      },
    ],

    tables: [
      {
        title: 'Department ledger',
        dataset: 'mart_finance_department',
        columns: [
          c('department', 'Department'),
          c('transaction_type', 'Category'),
          c('transaction_count', 'Transactions', 'number'),
          c('income_amount', 'Income', 'currency'),
          c('expense_amount', 'Expenses', 'currency'),
          c('net_ledger_amount', 'Net amount', 'currency'),
        ],
      },
    ],

    disclosure:
      'Simulated ledger only. This is not a complete income statement, double-entry accounting system or business profitability analysis.',
  },

  procurement: {
    title: 'Procurement',
    subtitle: 'Purchase orders and supplier operations.',
    monthlyDataset: 'mart_procurement_monthly',

    datasets: [
      'mart_procurement_monthly',
      'mart_procurement_supplier',
      'mart_procurement_status',
    ],

    metrics: rows => [
      m('Purchase orders', sum(rows, 'purchase_orders'), 'number'),

      m('Ordered value', sum(rows, 'ordered_value'), 'currency'),

      m(
        'Fulfillment rate',
        ratio(
          sum(rows, 'received_quantity'),
          sum(rows, 'active_ordered_quantity'),
        ),
        'percent',
      ),

      m(
        'Outstanding value',
        sum(rows, 'outstanding_value'),
        'currency',
      ),
    ],

    charts: [
      {
        title: 'Ordered and accepted value',
        dataset: 'mart_procurement_monthly',
        category: 'year_month',
        series: [
          s('ordered_value', 'Ordered'),
          s('accepted_value', 'Accepted', teal),
        ],
        kind: 'line',
        format: 'currency',
        period: true,
      },
      {
        title: 'Purchase order status',
        dataset: 'mart_procurement_status',
        category: 'order_status',
        series: [s('purchase_orders', 'Orders')],
        kind: 'donut',
        format: 'number',
        fullPeriod: true,
        categoryColors: {
          RECEIVED: green,
          PARTIALLY_RECEIVED: blue,
          PENDING: amber,
          CANCELLED: red,
        },
      },
      {
        title: 'Monthly fulfillment',
        dataset: 'mart_procurement_monthly',
        category: 'year_month',
        series: [s('fulfillment_rate_pct', 'Fulfillment', teal)],
        kind: 'line',
        format: 'percent',
        period: true,
      },
      {
        title: 'Supplier outstanding value',
        dataset: 'mart_procurement_supplier',
        category: 'supplier_id',
        series: [s('outstanding_value', 'Outstanding', amber)],
        kind: 'horizontal',
        format: 'currency',
        sort: 'outstanding_value',
        limit: 10,
        fullPeriod: true,
      },
    ],

    tables: [
      {
        title: 'Supplier performance',
        dataset: 'mart_procurement_supplier',
        columns: [
          c('supplier_name', 'Supplier'),
          c('purchase_orders', 'Orders', 'number'),
          c('ordered_value', 'Ordered', 'currency'),
          c('outstanding_value', 'Outstanding', 'currency'),
          c('on_time_rate_pct', 'On time', 'percent'),
          c('rejection_rate_pct', 'Rejection', 'percent'),
        ],
      },
      {
        title: 'Purchase order lifecycle',
        dataset: 'mart_procurement_status',
        columns: [
          c('order_status', 'Status'),
          c('purchase_orders', 'Orders', 'number'),
          c('ordered_value', 'Ordered', 'currency'),
          c('accepted_value', 'Accepted', 'currency'),
          c('outstanding_value', 'Outstanding', 'currency'),
        ],
      },
    ],

    disclosure:
      'Simulated procurement data. Fulfillment uses received quantity divided by active ordered quantity, excluding cancelled orders.',
  },
}

export function buildDerived(
  all: DatasetMap,
  monthly: DataRow[],
  domain: string,
): DatasetMap {
  const result = { ...all }

  if (domain === 'inventory') {
    result.derived_inventory_monthly = aggregateBy(
      monthly,
      'year_month',
      [
        'inbound_quantity',
        'outbound_quantity',
        'net_quantity_change',
        'movement_count',
        'damage_value',
      ],
    )
  }

  if (domain === 'logistics') {
    result.derived_delivery_status = [
      {
        status: 'On time',
        shipments: sum(monthly, 'on_time_shipments'),
      },
      {
        status: 'Late',
        shipments: sum(monthly, 'late_shipments'),
      },
    ]
  }

  return result
}

export function chartRows(
  rows: DataRow[],
  chart: ChartSpec,
) {
  let result = [...rows]

  if (chart.category === 'year_month') {
    result.sort((a, b) =>
      String(a.year_month).localeCompare(String(b.year_month))
    )
  }

  if (chart.sort) {
    result = ranked(
      result,
      chart.sort,
      chart.limit ?? result.length,
    )
  } else if (chart.limit) {
    result = result.slice(0, chart.limit)
  }

  return result
}
""")

# ==========================================================
# 256 - UNIFIED BUSINESS DASHBOARD
# ==========================================================

write("pages/workspace/BusinessDashboard.tsx", r"""
import { useState } from 'react'

import {
  Download,
  Info,
  RefreshCw,
} from 'lucide-react'

import PageHeader from '../../components/ui/PageHeader'
import MetricCard from '../../components/ui/MetricCard'
import ChartPanel from '../../components/ui/ChartPanel'
import DataState from '../../components/ui/DataState'
import AnalyticsTable from '../../components/ui/AnalyticsTable'
import AnalyticsFilters from '../../components/filters/AnalyticsFilters'
import BusinessChart from '../../components/charts/BusinessChart'

import { useDatasets } from '../../hooks/useDatasets'

import {
  format,
  monthFilter,
  uniqueValues,
  downloadCsv,
} from '../../lib/analytics'

import {
  configs,
  buildDerived,
  chartRows,
} from '../../features/analytics/businessConfig'

export default function BusinessDashboard({
  domain,
}: { domain: string }) {
  const config = configs[domain]

  const { data, loading, error, retry, rows } =
    useDatasets(config.datasets)

  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')

  const originalMonthly = rows(config.monthlyDataset)

  const months = uniqueValues(
    originalMonthly,
    'year_month',
  )

  const monthly = monthFilter(
    originalMonthly,
    start,
    end,
  )

  const derived = buildDerived(
    data,
    monthly,
    domain,
  )

  const metrics = config.metrics(monthly, data)

  return (
    <div className="workspace-page animate-appear">

      <PageHeader
        title={config.title}
        subtitle={config.subtitle}
        actions={
          <button
            className="bi-control"
            disabled={!monthly.length}
            onClick={() => downloadCsv(
              monthly,
              Object.keys(monthly[0] ?? {}),
              domain + '_monthly.csv',
            )}
          >
            <Download size={15} />
            Export monthly data
          </button>
        }
      />

      <AnalyticsFilters
        months={months}
        start={start}
        end={end}
        setStart={setStart}
        setEnd={setEnd}
      />

      <DataState
        loading={loading}
        error={error}
      />

      {error && (
        <button
          className="bi-control"
          onClick={retry}
        >
          <RefreshCw size={14} />
          Retry
        </button>
      )}

      {!loading && !error && (
        <>
          <div className="bi-metric-grid">
            {metrics.map(metric => (
              <MetricCard
                key={metric.label}
                label={metric.label}
                value={format(
                  metric.value,
                  metric.format,
                  metric.format === 'currency',
                )}
                detail={metric.detail ?? 'Selected reporting period'}
                condition={
                  Number.isFinite(metric.value)
                    ? metric.condition
                    : 'neutral'
                }
              />
            ))}
          </div>

          <div className="bi-chart-grid">
            {config.charts.map(chart => {
              let source = derived[chart.dataset] ?? []

              if (chart.period) {
                source = monthFilter(source, start, end)
              }

              return (
                <ChartPanel
                  key={chart.title}
                  title={chart.title}
                  subtitle={
                    chart.fullPeriod
                      ? 'Full-period comparison'
                      : 'Selected reporting period'
                  }
                >
                  <BusinessChart
                    rows={chartRows(source, chart)}
                    category={chart.category}
                    series={chart.series}
                    kind={chart.kind}
                    valueFormat={chart.format}
                    categoryColors={chart.categoryColors}
                  />
                </ChartPanel>
              )
            })}
          </div>

          <section className="bi-tables">
            {config.tables.map(table => (
              <AnalyticsTable
                key={table.dataset}
                title={table.title}
                rows={rows(table.dataset)}
                columns={table.columns}
                filename={table.dataset + '.csv'}
                note="Full-period records"
              />
            ))}
          </section>

          <div className="bi-disclosure">
            <Info size={16} />
            <p>{config.disclosure}</p>
          </div>
        </>
      )}
    </div>
  )
}
""")

# ==========================================================
# 257 - CONNECT ALL BUSINESS ROUTES
# ==========================================================

workspace_path = SRC / "pages/Workspace.tsx"
workspace = workspace_path.read_text(encoding="utf-8-sig")

if "import BusinessDashboard" not in workspace:
    workspace = (
        "import BusinessDashboard from './workspace/BusinessDashboard'\n"
        + workspace
    )

old_element = "element={<ModulePreview />}"

new_element = """element={
                    ['sales', 'inventory', 'logistics',
                     'finance', 'procurement'].includes(
                      item.path.replace('/workspace/', '')
                    )
                      ? <BusinessDashboard
                          key={item.path}
                          domain={item.path.replace('/workspace/', '')}
                        />
                      : <ModulePreview />
                  }"""

if old_element not in workspace:
    raise RuntimeError(
        "Expected workspace route structure not found"
    )

workspace = workspace.replace(old_element, new_element)

if "import '../styles/analytics.css'" not in workspace:
    workspace = (
        "import '../styles/analytics.css'\n"
        + workspace
    )

workspace_path.write_text(workspace, encoding="utf-8")

print("CONNECTED: All five business routes")

# ==========================================================
# 258 - PREMIUM MONOCHROME ANALYTICS STYLES
# ==========================================================

write("styles/analytics.css", r"""
.bi-filters {
  display: flex;
  align-items: center;
  gap: 18px;
  flex-wrap: wrap;
  margin-bottom: 25px;
  padding: 15px 0;
  font-size: 12px;
}

.bi-filter-label {
  color: var(--text-secondary);
  margin-right: auto;
  font-weight: 500;
}

.bi-filters label {
  display: flex;
  align-items: center;
  gap: 9px;
  color: var(--text-secondary);
}

.bi-filters select,
.bi-control {
  background: var(--surface);
  color: var(--foreground);
  border: 1px solid var(--border);
  border-radius: 6px;
  min-height: 35px;
  padding: 8px 12px;
  font-size: 12px;
}

.bi-control {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  transition: background 180ms;
}

.bi-control:hover:not(:disabled) {
  background: var(--surface-hover);
}

.bi-metric-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
  margin-bottom: 24px;
}

.bi-metric-grid .metric-card {
  min-width: 0;
}

.bi-metric-grid .metric-value {
  font-size: clamp(23px, 2.5vw, 33px);
  overflow-wrap: anywhere;
}

.bi-chart-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}

.bi-chart-grid .analysis-panel {
  padding: 23px;
}

.bi-chart {
  height: 300px;
}

.bi-chart-empty {
  display: grid;
  place-items: center;
  min-height: 180px;
  color: var(--text-muted);
  font-size: 12px;
}

.bi-donut {
  position: relative;
  height: 210px;
}

.bi-donut-center {
  position: absolute;
  inset: 0;
  pointer-events: none;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.bi-donut-center strong {
  font-size: 27px;
  font-weight: 550;
  letter-spacing: -.045em;
}

.bi-donut-center small {
  color: var(--text-muted);
}

.bi-donut-legend {
  display: grid;
  gap: 10px;
}

.bi-donut-legend > div {
  display: flex;
  gap: 9px;
  align-items: center;
  font-size: 11px;
}

.bi-donut-legend i {
  width: 7px;
  height: 7px;
  border-radius: 2px;
}

.bi-donut-legend span {
  color: var(--text-secondary);
  flex: 1;
}

.bi-donut-legend strong {
  font-weight: 500;
}

.bi-tables {
  margin-top: 30px;
  display: grid;
  gap: 25px;
}

.bi-table-panel {
  min-width: 0;
  border: 1px solid var(--border);
  background: var(--surface);
  border-radius: 9px;
  overflow: hidden;
}

.bi-table-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 18px;
  padding: 23px;
}

.bi-table-header h2 {
  font-weight: 550;
  font-size: 15px;
}

.bi-table-header p {
  color: var(--text-muted);
  font-size: 11px;
  margin-top: 5px;
}

.bi-table-actions,
.bi-table-search {
  display: flex;
  align-items: center;
  gap: 10px;
}

.bi-table-search {
  padding: 8px 10px;
  border: 1px solid var(--border);
  border-radius: 6px;
  color: var(--text-muted);
}

.bi-table-search input {
  width: 150px;
  background: transparent;
  border: 0;
  color: var(--foreground);
  outline: none;
  font-size: 12px;
}

.bi-table-scroll {
  overflow-x: auto;
}

.bi-table-scroll table {
  width: 100%;
  border-collapse: collapse;
  white-space: nowrap;
  font-size: 12px;
  text-align: left;
}

.bi-table-scroll th {
  background: var(--surface-secondary);
  color: var(--text-secondary);
  font-weight: 500;
  padding: 13px 20px;
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}

.bi-table-scroll th button {
  display: flex;
  align-items: center;
  gap: 8px;
}

.bi-table-scroll td {
  padding: 14px 20px;
  font-variant-numeric: tabular-nums;
  border-bottom: 1px solid var(--border);
}

.bi-table-scroll tbody tr:hover {
  background: var(--surface-hover);
}

.bi-table-footer {
  padding: 15px 23px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 11px;
  color: var(--text-muted);
}

.bi-table-footer > div {
  display: flex;
  align-items: center;
  gap: 12px;
}

.bi-disclosure {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  color: var(--text-muted);
  font-size: 11px;
  line-height: 1.7;
  margin-top: 28px;
}

.bi-disclosure svg {
  flex-shrink: 0;
}

@media (max-width: 1250px) {
  .bi-metric-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .bi-chart-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .bi-metric-grid {
    gap: 10px;
  }

  .bi-chart-grid .analysis-panel {
    padding: 15px;
  }

  .bi-table-header {
    padding: 16px;
  }

  .bi-filters {
    gap: 12px;
  }

  .bi-filter-label {
    width: 100%;
  }

  .bi-chart {
    height: 270px;
  }

  .bi-table-search input {
    width: 115px;
  }
}
""")

# ==========================================================
# 259 - VERIFY DATA CONTRACTS
# ==========================================================

catalog = json.loads(
    (WEB / "public/data/catalog.json")
    .read_text(encoding="utf-8-sig")
)

datasets = {
    item["name"]: item
    for item in catalog["datasets"]
}

required = {
    "mart_sales_monthly": [
        "year_month", "gross_sales",
        "net_merchandise_sales",
        "cancellation_value", "sales_orders"
    ],
    "mart_sales_country": [
        "country_name", "gross_sales",
        "sales_orders", "known_customers",
        "average_order_value"
    ],
    "mart_sales_product": [
        "stock_code", "product_description",
        "sales_orders", "units_sold", "gross_sales"
    ],
    "mart_inventory_monthly": [
        "year_month", "movement_count",
        "inbound_quantity", "outbound_quantity",
        "net_quantity_change", "damage_value"
    ],
    "mart_inventory_warehouse": [
        "warehouse_id", "city", "capacity",
        "closing_quantity", "zero_stock_products",
        "capacity_utilization_pct"
    ],
    "mart_logistics_monthly": [
        "year_month", "shipments",
        "on_time_shipments", "late_shipments",
        "shipping_cost"
    ],
    "mart_logistics_carrier": [
        "carrier_id", "carrier_name", "transport_mode",
        "shipments", "on_time_rate_pct",
        "average_delivery_hours", "shipping_cost"
    ],
    "mart_logistics_country": [
        "destination_country", "shipments",
        "on_time_rate_pct", "shipping_cost"
    ],
    "mart_finance_monthly": [
        "year_month", "simulated_expenses",
        "simulated_other_income",
        "net_ledger_amount", "transaction_count"
    ],
    "mart_finance_department": [
        "department", "transaction_type",
        "transaction_count", "income_amount",
        "expense_amount", "net_ledger_amount"
    ],
    "mart_procurement_monthly": [
        "year_month", "purchase_orders",
        "ordered_value", "accepted_value",
        "received_quantity", "active_ordered_quantity",
        "outstanding_value", "fulfillment_rate_pct"
    ],
    "mart_procurement_supplier": [
        "supplier_id", "supplier_name",
        "purchase_orders", "ordered_value",
        "outstanding_value", "on_time_rate_pct",
        "rejection_rate_pct"
    ],
    "mart_procurement_status": [
        "order_status", "purchase_orders",
        "ordered_value", "accepted_value",
        "outstanding_value"
    ],
    "mart_executive_kpis": [
        "metric_name", "metric_value"
    ],
    "analytics_08_inventory_stock_alerts": []
}

print()
print("VALIDATING ANALYTICAL DATA CONTRACTS")
print("=" * 80)

errors = []
checked = 0

for name, columns in required.items():
    if name not in datasets:
        errors.append(f"Missing dataset: {name}")
        continue

    item = datasets[name]

    path = WEB / "public" / item["json"]["url"].lstrip("/")

    if not path.is_file():
        errors.append(f"Missing JSON file: {name}")
        continue

    rows = json.loads(path.read_text(encoding="utf-8-sig"))

    if not isinstance(rows, list):
        errors.append(f"Invalid JSON dataset: {name}")
        continue

    missing = set(columns) - set(rows[0] if rows else [])

    if missing:
        errors.append(
            f"{name}: missing columns {sorted(missing)}"
        )
        continue

    if len(rows) != item["records"]:
        errors.append(f"Row count mismatch: {name}")
        continue

    checked += 1

    print(f"PASS: {name:<44} {len(rows):>8,} rows")

if errors:
    for error in errors:
        print(f"ERROR: {error}")

    raise SystemExit(1)

# ==========================================================
# 260 - ANALYTICS AUDIT
# ==========================================================

summary = {
    "project": "NexusDW",
    "steps": "246-260",
    "business_modules": [
        "sales", "inventory", "logistics",
        "finance", "procurement"
    ],
    "modules_generated": 5,
    "chart_configurations": 20,
    "metric_configurations": 20,
    "table_configurations": 8,
    "dataset_contracts_validated": checked,
    "public_datasets": len(datasets),
    "date_filters": True,
    "full_period_scope_disclosed": True,
    "searchable_tables": True,
    "sortable_tables": True,
    "csv_downloads": True,
    "expandable_charts": True,
    "monochrome_design": True,
    "backup": str(BACKUP),
    "browser_runtime_verified": False
}

(ROOT / "reports/web_analytics_summary.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("=" * 80)
print("NEXUSDW BUSINESS ANALYTICS GENERATED")
print("=" * 80)
print("Business dashboards: 5")
print("KPI configurations: 20")
print("Interactive charts: 20")
print("Analytical tables: 8")
print(f"Validated dataset contracts: {checked}")
print("Period filtering: IMPLEMENTED")
print("Search and sorting: IMPLEMENTED")
print("CSV downloads: IMPLEMENTED")
print("Landing page: PRESERVED")
print("Monochrome design: PRESERVED")
print(f"Source backup: {BACKUP}")
