from pathlib import Path
from datetime import datetime
import json
import shutil

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "apps/web"
SRC = WEB / "src"

BACKUP = (
    ROOT / "data/processed/web_source_backups"
    / ("sql_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
)

shutil.copytree(SRC, BACKUP)

def write(relative, content):
    path = SRC / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")
    print(f"CREATED: {relative}")

# ==========================================================
# 261-263 - BROWSER DUCKDB ENGINE
# ==========================================================

write("lib/duckdb.ts", r"""
import * as duckdb from '@duckdb/duckdb-wasm'

import wasmMvp from
  '@duckdb/duckdb-wasm/dist/duckdb-mvp.wasm?url'

import wasmEh from
  '@duckdb/duckdb-wasm/dist/duckdb-eh.wasm?url'

import workerMvp from
  '@duckdb/duckdb-wasm/dist/duckdb-browser-mvp.worker.js?url'

import workerEh from
  '@duckdb/duckdb-wasm/dist/duckdb-browser-eh.worker.js?url'

import { loadCatalog } from './data'
import type { DataRow } from '../types/catalog'

const bundles: duckdb.DuckDBBundles = {
  mvp: {
    mainModule: wasmMvp,
    mainWorker: workerMvp,
  },
  eh: {
    mainModule: wasmEh,
    mainWorker: workerEh,
  },
}

export interface QueryResult {
  columns: string[]
  rows: DataRow[]
  elapsedMs: number
  truncated: boolean
}

export const RESULT_LIMIT = 5000

let database: duckdb.AsyncDuckDB | undefined
let initializing: Promise<duckdb.AsyncDuckDB> | undefined
let generation = 0
let executing = false

function quoteIdentifier(value: string) {
  return '"' + value.replaceAll('"', '""') + '"'
}

function quoteLiteral(value: string) {
  return "'" + value.replaceAll("'", "''") + "'"
}

function normalize(value: unknown):
  string | number | boolean | null {

  if (value === null || value === undefined) {
    return null
  }

  if (typeof value === 'bigint') {
    return value.toString()
  }

  if (
    typeof value === 'number' ||
    typeof value === 'string' ||
    typeof value === 'boolean'
  ) {
    return value
  }

  if (value instanceof Date) {
    return value.toISOString()
  }

  try {
    return String(value)
  } catch {
    return '[Complex value]'
  }
}

async function createDatabase(
  onProgress?: (message: string) => void,
) {
  const currentGeneration = generation

  onProgress?.('Starting analytical engine...')

  const bundle = await duckdb.selectBundle(bundles)

  if (!bundle.mainWorker) {
    throw new Error('DuckDB worker unavailable')
  }

  const worker = new Worker(bundle.mainWorker)

  const db = new duckdb.AsyncDuckDB(
    new duckdb.ConsoleLogger(),
    worker,
  )

  try {
    await db.instantiate(
      bundle.mainModule,
      bundle.pthreadWorker,
    )

    if (currentGeneration !== generation) {
      throw new Error('Engine initialization cancelled')
    }

    database = db

    await db.open({
      query: {
        castDecimalToDouble: true,
      },
    })

    const catalog = await loadCatalog()
    const connection = await db.connect()

    try {
      // Disable automatic extension installation/loading.
      // Only the bundled local analytical engine is needed.
      await connection.query(
        'SET autoinstall_known_extensions = false'
      )

      await connection.query(
        'SET autoload_known_extensions = false'
      )

      for (
        let index = 0;
        index < catalog.datasets.length;
        index++
      ) {
        if (currentGeneration !== generation) {
          throw new Error('Engine initialization cancelled')
        }

        const dataset = catalog.datasets[index]

        if (!/^[a-z][a-z0-9_]*$/.test(dataset.name)) {
          throw new Error(
            'Invalid dataset name: ' + dataset.name
          )
        }

        onProgress?.(
          `Preparing dataset ${index + 1} / ` +
          catalog.datasets.length
        )

        const url = new URL(
          dataset.parquet.url,
          window.location.origin + import.meta.env.BASE_URL,
        )

        if (url.origin !== window.location.origin) {
          throw new Error('External dataset URL rejected')
        }

        const response = await fetch(url)

        if (!response.ok) {
          throw new Error(
            'Could not load ' + dataset.name
          )
        }

        const bytes = new Uint8Array(
          await response.arrayBuffer()
        )

        if (bytes.byteLength !== dataset.parquet.size_bytes) {
          throw new Error(
            'Dataset size mismatch: ' + dataset.name
          )
        }

        const filename = dataset.name + '.parquet'

        await db.registerFileBuffer(filename, bytes)

        await connection.query(
          `CREATE VIEW ${quoteIdentifier(dataset.name)}
           AS SELECT *
           FROM read_parquet(${quoteLiteral(filename)})`
        )
      }

      // Restrict external access after local files are registered.
      // If the installed engine cannot apply this setting,
      // initialization fails rather than silently weakening it.
      await connection.query(
        'SET enable_external_access = false'
      )

      // Smoke test the registered views.
      const result = await connection.query(
        'SELECT COUNT(*) AS records FROM mart_executive_kpis'
      )

      const count = Number(
        result.toArray()[0]?.records ?? 0
      )

      if (count !== 15) {
        throw new Error(
          'Executive dataset smoke test failed: ' + count
        )
      }

    } finally {
      await connection.close()
    }

    if (currentGeneration !== generation) {
      throw new Error('Engine initialization cancelled')
    }

    onProgress?.('Engine ready')

    return db

  } catch (error) {
    if (database === db) {
      database = undefined
    }

    await db.terminate().catch(() => {})

    throw error
  }
}

export async function getDatabase(
  onProgress?: (message: string) => void,
) {
  if (!initializing) {
    const pending = createDatabase(onProgress)

    initializing = pending

    pending.catch(() => {
      if (initializing === pending) {
        initializing = undefined
      }
    })
  }

  return initializing
}

export async function resetDatabase() {
  generation++

  const current = database

  database = undefined
  initializing = undefined
  executing = false

  if (current) {
    await current.terminate().catch(() => {})
  }
}

export async function executeQuery(
  sql: string,
  onProgress?: (message: string) => void,
): Promise<QueryResult> {

  if (executing) {
    throw new Error('Another query is already running')
  }

  // Accept a single SELECT or WITH query.
  // This is a usability restriction, not a standalone
  // SQL security sandbox.
  const statement = sql.trim().replace(/;$/, '').trim()

  if (!/^(SELECT|WITH)\b/i.test(statement)) {
    throw new Error(
      'Only SELECT and WITH queries are supported.'
    )
  }

  if (statement.includes(';')) {
    throw new Error(
      'Run one SQL statement at a time.'
    )
  }

  if (
    /\b(INSTALL|LOAD|ATTACH|DETACH|COPY|EXPORT|IMPORT|PRAGMA|CALL|SET|CREATE|DROP|ALTER|INSERT|UPDATE|DELETE|MERGE|REPLACE)\b/i
      .test(statement)
  ) {
    throw new Error(
      'Use read-only analytical SQL in this workspace.'
    )
  }

  executing = true

  const currentGeneration = generation

  let timeout: ReturnType<typeof setTimeout> | undefined
  let connection: duckdb.AsyncDuckDBConnection | undefined

  try {
    const db = await getDatabase(onProgress)

    if (currentGeneration !== generation) {
      throw new Error('Query cancelled')
    }

    connection = await db.connect()

    onProgress?.('Executing query...')

    const start = performance.now()

    const execution = connection.query(
      `SELECT *
       FROM (${statement}) AS nexus_result
       LIMIT ${RESULT_LIMIT + 1}`
    )

    const deadline = new Promise<never>((_, reject) => {
      timeout = setTimeout(() => {
        reject(new Error(
          'Query exceeded the 20-second execution limit.'
        ))

        void resetDatabase()
      }, 20000)
    })

    const result = await Promise.race([
      execution,
      deadline,
    ])

    const elapsedMs = performance.now() - start

    const columns = result.schema.fields.map(
      field => field.name
    )

    const truncated = result.numRows > RESULT_LIMIT

    const rows = result.toArray()
      .slice(0, RESULT_LIMIT)
      .map(row =>
        Object.fromEntries(
          columns.map(column => [
            column,
            normalize(row[column]),
          ])
        ) as DataRow
      )

    return {
      columns,
      rows,
      elapsedMs,
      truncated,
    }

  } finally {
    if (timeout) clearTimeout(timeout)

    if (currentGeneration === generation) {
      executing = false

      if (connection) {
        await connection.close().catch(() => {})
      }
    }
  }
}
""")

# ==========================================================
# 264 - PREBUILT ANALYTICAL QUERIES
# ==========================================================

write("features/sql/queryTemplates.ts", r"""
export const queryTemplates = [
  {
    name: 'Executive KPIs',
    category: 'Overview',
    sql: `SELECT
    metric_name,
    metric_value,
    metric_unit,
    data_origin
FROM mart_executive_kpis
ORDER BY metric_name;`,
  },
  {
    name: 'Monthly sales performance',
    category: 'Sales',
    sql: `SELECT
    year_month,
    ROUND(gross_sales, 2) AS gross_sales,
    ROUND(net_merchandise_sales, 2) AS net_sales,
    sales_orders
FROM mart_sales_monthly
ORDER BY year_month;`,
  },
  {
    name: 'Top 10 products',
    category: 'Sales',
    sql: `SELECT
    stock_code,
    product_description,
    ROUND(gross_sales, 2) AS gross_sales
FROM mart_sales_product
ORDER BY gross_sales DESC
LIMIT 10;`,
  },
  {
    name: 'Monthly sales growth',
    category: 'Advanced SQL',
    sql: `WITH monthly AS (
    SELECT
        year_month,
        gross_sales,
        LAG(gross_sales) OVER (
            ORDER BY year_month
        ) AS previous_sales
    FROM mart_sales_monthly
)
SELECT
    year_month,
    ROUND(gross_sales, 2) AS sales,
    ROUND(
        100.0 * (gross_sales - previous_sales)
        / NULLIF(previous_sales, 0),
        2
    ) AS growth_pct
FROM monthly
ORDER BY year_month;`,
  },
  {
    name: 'Running sales total',
    category: 'Advanced SQL',
    sql: `SELECT
    year_month,
    gross_sales,
    SUM(gross_sales) OVER (
        ORDER BY year_month
        ROWS BETWEEN UNBOUNDED PRECEDING
        AND CURRENT ROW
    ) AS cumulative_sales
FROM mart_sales_monthly
ORDER BY year_month;`,
  },
  {
    name: 'Sales by country',
    category: 'Sales',
    sql: `SELECT
    country_name,
    gross_sales,
    ROUND(
        gross_sales * 100.0
        / NULLIF(SUM(gross_sales) OVER (), 0),
        2
    ) AS contribution_pct
FROM mart_sales_country
ORDER BY gross_sales DESC;`,
  },
  {
    name: 'Warehouse capacity',
    category: 'Inventory',
    sql: `SELECT
    warehouse_id,
    city,
    capacity,
    closing_quantity,
    capacity_utilization_pct
FROM mart_inventory_warehouse
ORDER BY capacity_utilization_pct DESC;`,
  },
  {
    name: 'Carrier performance ranking',
    category: 'Logistics',
    sql: `SELECT
    carrier_name,
    shipments,
    on_time_rate_pct,
    DENSE_RANK() OVER (
        ORDER BY on_time_rate_pct DESC
    ) AS carrier_rank
FROM mart_logistics_carrier
ORDER BY carrier_rank;`,
  },
  {
    name: 'Weighted delivery rate',
    category: 'Logistics',
    sql: `SELECT
    SUM(shipments) AS shipments,
    SUM(on_time_shipments) AS on_time,
    SUM(late_shipments) AS late,
    ROUND(
        100.0 * SUM(on_time_shipments)
        / NULLIF(SUM(shipments), 0),
        2
    ) AS on_time_pct
FROM mart_logistics_monthly;`,
  },
  {
    name: 'Simulated financial ledger',
    category: 'Finance',
    sql: `SELECT
    year_month,
    simulated_expenses,
    simulated_other_income,
    net_ledger_amount
FROM mart_finance_monthly
ORDER BY year_month;`,
  },
  {
    name: 'Outstanding supplier value',
    category: 'Procurement',
    sql: `SELECT
    supplier_name,
    purchase_orders,
    outstanding_value,
    rejection_rate_pct
FROM mart_procurement_supplier
ORDER BY outstanding_value DESC
LIMIT 20;`,
  },
  {
    name: 'Procurement fulfillment',
    category: 'Procurement',
    sql: `SELECT
    SUM(purchase_orders) AS purchase_orders,
    SUM(received_quantity) AS received_units,
    ROUND(
        SUM(received_quantity) * 100.0
        / NULLIF(SUM(active_ordered_quantity), 0),
        2
    ) AS fulfillment_pct
FROM mart_procurement_monthly;`,
  },
]
""")

# ==========================================================
# 265 - DATASET CATALOG HOOK
# ==========================================================

write("hooks/useCatalog.ts", r"""
import { useEffect, useState } from 'react'
import { loadCatalog } from '../lib/data'
import type { Catalog } from '../types/catalog'

export function useCatalog() {
  const [catalog, setCatalog] =
    useState<Catalog | null>(null)

  const [error, setError] = useState('')

  useEffect(() => {
    let active = true

    loadCatalog()
      .then(result => {
        if (active) setCatalog(result)
      })
      .catch(error => {
        if (active) {
          setError(
            error instanceof Error
              ? error.message
              : String(error)
          )
        }
      })

    return () => {
      active = false
    }
  }, [])

  return {
    catalog,
    error,
    loading: !catalog && !error,
  }
}
""")

# ==========================================================
# 266-268 - DATA EXPLORER
# ==========================================================

write("pages/workspace/DataExplorer.tsx", r"""
import { useEffect, useState } from 'react'

import {
  Database,
  Search,
  Table2,
  ArrowUpRight,
  Download,
  Copy,
  Check,
  Columns3,
} from 'lucide-react'

import { Link } from 'react-router-dom'

import PageHeader from '../../components/ui/PageHeader'
import DataState from '../../components/ui/DataState'
import AnalyticsTable from '../../components/ui/AnalyticsTable'

import { useCatalog } from '../../hooks/useCatalog'
import { useDatasets } from '../../hooks/useDatasets'

import type { Dataset } from '../../types/catalog'

function DatasetDetails({
  dataset,
}: { dataset: Dataset }) {
  const { rows, loading, error } = useDatasets([
    dataset.name,
  ])

  const [tab, setTab] = useState<'data' | 'schema'>('data')
  const [copied, setCopied] = useState(false)

  const records = rows(dataset.name)

  const columns = dataset.columns.map(key => ({
    key,
    label: key,
  }))

  async function copyName() {
    try {
      await navigator.clipboard.writeText(dataset.name)
      setCopied(true)

      window.setTimeout(() => setCopied(false), 1500)
    } catch {
      setCopied(false)
    }
  }

  function downloadParquet() {
    const url =
      import.meta.env.BASE_URL +
      dataset.parquet.url.replace(/^\/+/, '')

    const a = document.createElement('a')
    a.href = url
    a.download = dataset.name + '.parquet'
    a.click()
  }

  return (
    <div className="dataset-detail">

      <header className="dataset-heading">
        <div>
          <div className="dataset-type">
            {dataset.name.startsWith('mart_')
              ? 'Analytics mart'
              : 'Advanced analysis'}
          </div>

          <h2>{dataset.name}</h2>
        </div>

        <button
          className="bi-control"
          onClick={copyName}
          aria-label="Copy dataset name"
        >
          {copied ? <Check size={15} /> : <Copy size={15} />}
        </button>
      </header>

      <div className="dataset-metadata">
        <div>
          <span>Records</span>
          <strong>{dataset.records.toLocaleString('en-GB')}</strong>
        </div>

        <div>
          <span>Columns</span>
          <strong>{dataset.columns.length}</strong>
        </div>

        <div>
          <span>Parquet</span>
          <strong>
            {(dataset.parquet.size_bytes / 1024).toFixed(1)} KB
          </strong>
        </div>
      </div>

      <p className="dataset-provenance">
        Data origin: {dataset.data_origins.join(', ') || 'See catalog'}
      </p>

      <div className="dataset-actions">
        <Link
          className="bi-control"
          to={
            '/workspace/sql?dataset=' +
            encodeURIComponent(dataset.name)
          }
        >
          Query dataset <ArrowUpRight size={15} />
        </Link>

        <button
          className="bi-control"
          onClick={downloadParquet}
        >
          <Download size={15} /> Parquet
        </button>
      </div>

      <div className="developer-tabs">
        <button
          className={tab === 'data' ? 'active' : ''}
          onClick={() => setTab('data')}
        >
          <Table2 size={15} /> Records
        </button>

        <button
          className={tab === 'schema' ? 'active' : ''}
          onClick={() => setTab('schema')}
        >
          <Columns3 size={15} /> Columns
        </button>
      </div>

      <DataState loading={loading} error={error} />

      {!loading && !error && tab === 'data' && (
        <AnalyticsTable
          title="Dataset records"
          rows={records}
          columns={columns}
          filename={dataset.name + '.csv'}
          note="Published analytical export"
        />
      )}

      {!loading && !error && tab === 'schema' && (
        <section className="schema-list">
          {dataset.columns.map((column, index) => {
            const sample = records.find(
              row => row[column] !== null &&
                     row[column] !== undefined
            )?.[column]

            return (
              <div key={column}>
                <span>{index + 1}</span>
                <code>{column}</code>
                <small>
                  {sample === undefined
                    ? 'Unknown'
                    : typeof sample}
                </small>
              </div>
            )
          })}

          <p>
            Types shown here describe the JSON export.
            Use DESCRIBE through a supported query or the
            SQL catalog for physical analytical types.
          </p>
        </section>
      )}
    </div>
  )
}

export default function DataExplorer() {
  const { catalog, loading, error } = useCatalog()

  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('all')
  const [selected, setSelected] = useState('')

  const datasets = catalog?.datasets ?? []

  useEffect(() => {
    if (!selected && datasets.length) {
      setSelected(datasets[0].name)
    }
  }, [datasets, selected])

  const filtered = datasets.filter(dataset =>
    dataset.name.toLowerCase().includes(query.toLowerCase())
    && (
      category === 'all'
      || (
        category === 'marts'
          ? dataset.name.startsWith('mart_')
          : dataset.name.startsWith('analytics_')
      )
    )
  )

  const current = datasets.find(
    dataset => dataset.name === selected
  )

  return (
    <div className="workspace-page animate-appear">

      <PageHeader
        title="Data explorer"
        subtitle="Discover and inspect published warehouse data."
      />

      <DataState loading={loading} error={error} />

      {catalog && (
        <div className="developer-layout">

          <aside className="dataset-sidebar">

            <div className="developer-sidebar-title">
              <Database size={17} />
              Datasets
              <span>{catalog.dataset_count}</span>
            </div>

            <label className="developer-search">
              <Search size={15} />

              <input
                value={query}
                onChange={event => setQuery(event.target.value)}
                placeholder="Find dataset..."
                aria-label="Find dataset"
              />
            </label>

            <select
              className="developer-select"
              value={category}
              onChange={event => setCategory(event.target.value)}
              aria-label="Dataset category"
            >
              <option value="all">All datasets</option>
              <option value="marts">Business marts</option>
              <option value="analytics">Advanced analytics</option>
            </select>

            <div className="dataset-list">
              {filtered.map(dataset => (
                <button
                  className={
                    'dataset-list-item ' +
                    (selected === dataset.name ? 'active' : '')
                  }
                  key={dataset.name}
                  title={dataset.name}
                  onClick={() => setSelected(dataset.name)}
                >
                  <Table2 size={15} />

                  <span>{dataset.name}</span>
                </button>
              ))}

              {!filtered.length && (
                <p className="text-muted text-xs p-3">
                  No matching datasets
                </p>
              )}
            </div>
          </aside>

          {current && (
            <DatasetDetails
              key={current.name}
              dataset={current}
            />
          )}

        </div>
      )}
    </div>
  )
}
""")

# ==========================================================
# 269 - MONOCHROME SQL EDITOR
# ==========================================================

write("features/sql/SqlEditor.tsx", r"""
import CodeMirror from '@uiw/react-codemirror'
import { sql, PostgreSQL } from '@codemirror/lang-sql'
import { EditorView, keymap } from '@codemirror/view'

import {
  HighlightStyle,
  syntaxHighlighting,
} from '@codemirror/language'

import { tags } from '@lezer/highlight'
import { useTheme } from '../../hooks/useTheme'

const monochromeHighlight = HighlightStyle.define([
  {
    tag: tags.keyword,
    color: 'var(--foreground)',
    fontWeight: '700',
  },
  {
    tag: tags.string,
    color: 'var(--text-secondary)',
  },
  {
    tag: tags.number,
    color: 'var(--foreground)',
  },
  {
    tag: tags.comment,
    color: 'var(--text-muted)',
    fontStyle: 'italic',
  },
  {
    tag: tags.operator,
    color: 'var(--text-secondary)',
  },
  {
    tag: tags.variableName,
    color: 'var(--foreground)',
  },
])

const editorTheme = EditorView.theme({
  '&': {
    backgroundColor: 'var(--surface)',
    color: 'var(--foreground)',
    fontSize: '13px',
  },
  '.cm-scroller': {
    fontFamily: 'var(--font-code)',
    lineHeight: '1.9',
  },
  '.cm-content': {
    caretColor: 'var(--foreground)',
    padding: '18px 0',
  },
  '.cm-gutters': {
    backgroundColor: 'var(--surface)',
    color: 'var(--text-muted)',
    borderRight: '1px solid var(--border)',
  },
  '.cm-activeLine': {
    backgroundColor: 'var(--surface-hover)',
  },
  '.cm-activeLineGutter': {
    backgroundColor: 'var(--surface-hover)',
  },
  '.cm-cursor': {
    borderLeftColor: 'var(--foreground)',
  },
  '&.cm-focused .cm-selectionBackground': {
    backgroundColor: 'var(--surface-active)',
  },
})

interface Props {
  value: string
  onChange: (value: string) => void
  onRun: () => void
  disabled: boolean
}

export default function SqlEditor({
  value,
  onChange,
  onRun,
  disabled,
}: Props) {
  const { theme } = useTheme()

  return (
    <CodeMirror
      value={value}
      height="330px"
      theme={theme}
      editable={!disabled}
      onChange={onChange}
      basicSetup={{
        lineNumbers: true,
        highlightActiveLine: true,
        foldGutter: false,
        bracketMatching: true,
        autocompletion: true,
      }}
      extensions={[
        sql({ dialect: PostgreSQL }),
        editorTheme,
        syntaxHighlighting(monochromeHighlight),
        keymap.of([
          {
            key: 'Mod-Enter',
            run: () => {
              if (!disabled) onRun()
              return true
            },
          },
        ]),
      ]}
    />
  )
}
""")

# ==========================================================
# 270-272 - FUNCTIONAL SQL WORKSPACE
# ==========================================================

write("pages/workspace/SQLWorkspace.tsx", r"""
import { useEffect, useRef, useState } from 'react'

import {
  Play,
  Square,
  History,
  Database,
  Table2,
  ChevronDown,
  ChevronRight,
  Terminal,
  Clock,
  Search,
  RotateCcw,
} from 'lucide-react'

import { useSearchParams } from 'react-router-dom'

import PageHeader from '../../components/ui/PageHeader'
import AnalyticsTable from '../../components/ui/AnalyticsTable'
import DataState from '../../components/ui/DataState'

import { useCatalog } from '../../hooks/useCatalog'

import SqlEditor from '../../features/sql/SqlEditor'

import {
  queryTemplates,
} from '../../features/sql/queryTemplates'

import {
  executeQuery,
  resetDatabase,
  type QueryResult,
} from '../../lib/duckdb'

interface HistoryItem {
  sql: string
  time: string
  elapsedMs: number
  rows: number
}

const HISTORY_KEY = 'nexusdw-sql-history'

function readHistory(): HistoryItem[] {
  try {
    const items = JSON.parse(
      localStorage.getItem(HISTORY_KEY) ?? '[]'
    )

    return Array.isArray(items) ? items.slice(0, 25) : []
  } catch {
    return []
  }
}

export default function SQLWorkspace() {
  const { catalog, loading, error: catalogError } =
    useCatalog()

  const [params] = useSearchParams()

  const [statement, setStatement] = useState(
    queryTemplates[0].sql
  )

  const [queryHistory, setQueryHistory] =
    useState<HistoryItem[]>(readHistory)

  const [result, setResult] =
    useState<QueryResult | null>(null)

  const [busy, setBusy] = useState(false)
  const [status, setStatus] = useState('Ready')
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [expanded, setExpanded] = useState<string[]>([])

  const [sidebarTab, setSidebarTab] =
    useState<'schema' | 'templates' | 'history'>('schema')

  const runId = useRef(0)
  const inFlight = useRef(false)

  const selectedDataset = params.get('dataset')

  useEffect(() => {
    if (
      selectedDataset &&
      catalog?.datasets.some(
        dataset => dataset.name === selectedDataset
      )
    ) {
      setStatement(
        `SELECT *\nFROM "${selectedDataset}"\nLIMIT 100;`
      )
    }
  }, [selectedDataset, catalog])

  useEffect(() => {
    return () => {
      runId.current++
      if (inFlight.current) {
        void resetDatabase()
      }
    }
  }, [])

  function saveHistory(item: HistoryItem) {
    setQueryHistory(previous => {
      const next = [item, ...previous].slice(0, 25)

      try {
        localStorage.setItem(
          HISTORY_KEY,
          JSON.stringify(next)
        )
      } catch {
        // History remains available in this session.
      }

      return next
    })
  }

  async function run() {
    if (inFlight.current || !statement.trim()) return

    const id = ++runId.current

    inFlight.current = true
    setBusy(true)
    setError('')
    setResult(null)
    setStatus('Preparing query...')

    try {
      const output = await executeQuery(
        statement,
        message => {
          if (id === runId.current) setStatus(message)
        }
      )

      if (id !== runId.current) return

      setResult(output)
      setStatus('Query completed')

      saveHistory({
        sql: statement,
        time: new Date().toISOString(),
        elapsedMs: output.elapsedMs,
        rows: output.rows.length,
      })

    } catch (error) {
      if (id === runId.current) {
        setError(
          error instanceof Error
            ? error.message
            : String(error)
        )

        setStatus('Query failed')
      }
    } finally {
      if (id === runId.current) {
        setBusy(false)
        inFlight.current = false
      }
    }
  }

  async function stop() {
    runId.current++

    setStatus('Stopping engine...')

    await resetDatabase()

    inFlight.current = false
    setBusy(false)
    setStatus('Query cancelled')
  }

  const datasets = catalog?.datasets.filter(
    dataset =>
      dataset.name.toLowerCase()
        .includes(search.toLowerCase())
  ) ?? []

  return (
    <div className="workspace-page animate-appear">

      <PageHeader
        title="SQL workspace"
        subtitle="Query your data directly in the browser."
      />

      <DataState loading={loading} error={catalogError} />

      <div className="developer-layout sql-layout">

        <aside className="dataset-sidebar">

          <div className="sql-sidebar-tabs">
            <button
              className={sidebarTab === 'schema' ? 'active' : ''}
              onClick={() => setSidebarTab('schema')}
              aria-label="Dataset schema"
              title="Dataset schema"
            >
              <Database size={17} />
            </button>

            <button
              className={sidebarTab === 'templates' ? 'active' : ''}
              onClick={() => setSidebarTab('templates')}
              aria-label="Query templates"
              title="Query templates"
            >
              <Terminal size={17} />
            </button>

            <button
              className={sidebarTab === 'history' ? 'active' : ''}
              onClick={() => setSidebarTab('history')}
              aria-label="Query history"
              title="Query history"
            >
              <History size={17} />
            </button>
          </div>

          {sidebarTab === 'schema' && (
            <>
              <label className="developer-search">
                <Search size={14} />

                <input
                  value={search}
                  onChange={e => setSearch(e.target.value)}
                  placeholder="Find table..."
                  aria-label="Find table"
                />
              </label>

              <div className="dataset-list">
                {datasets.map(dataset => {
                  const isOpen = expanded.includes(dataset.name)

                  return (
                    <div key={dataset.name}>
                      <button
                        className="dataset-list-item"
                        title={dataset.name}
                        aria-expanded={isOpen}
                        onClick={() => setExpanded(previous =>
                          isOpen
                            ? previous.filter(name =>
                                name !== dataset.name
                              )
                            : [...previous, dataset.name]
                        )}
                      >
                        {isOpen
                          ? <ChevronDown size={13} />
                          : <ChevronRight size={13} />}

                        <Table2 size={13} />

                        <span>{dataset.name}</span>
                      </button>

                      {isOpen && (
                        <div className="sql-schema-columns">

                          <button
                            className="bi-control"
                            disabled={busy}
                            onClick={() => setStatement(
                              `SELECT *\nFROM "${dataset.name}"\nLIMIT 100;`
                            )}
                          >
                            Query table
                          </button>

                          {dataset.columns.map(column => (
                            <code key={column}>{column}</code>
                          ))}
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            </>
          )}

          {sidebarTab === 'templates' && (
            <div className="sql-template-list">
              {queryTemplates.map(template => (
                <button
                  key={template.name}
                  disabled={busy}
                  onClick={() => setStatement(template.sql)}
                >
                  <small>{template.category}</small>
                  <span>{template.name}</span>
                </button>
              ))}
            </div>
          )}

          {sidebarTab === 'history' && (
            <div className="sql-template-list">

              <button
                disabled={busy}
                onClick={() => {
                  setQueryHistory([])
                  try {
                    localStorage.removeItem(HISTORY_KEY)
                  } catch {}
                }}
              >
                <span>Clear history</span>
              </button>

              {queryHistory.map((item, index) => (
                <button
                  key={item.time + index}
                  disabled={busy}
                  onClick={() => setStatement(item.sql)}
                >
                  <small>
                    {item.elapsedMs.toFixed(1)} ms · {item.rows} rows
                  </small>

                  <code>{item.sql.slice(0, 60)}</code>
                </button>
              ))}

              {!queryHistory.length && (
                <p className="text-muted text-xs p-3">
                  No queries executed yet.
                </p>
              )}
            </div>
          )}

        </aside>

        <div className="sql-main">

          <section className="sql-editor-panel">

            <header className="sql-editor-toolbar">

              <div className="sql-editor-title">
                <Terminal size={16} />
                query.sql
              </div>

              <div className="sql-editor-actions">

                <button
                  className="bi-control"
                  disabled={busy}
                  onClick={() => setStatement('SELECT 1;')}
                  aria-label="Reset editor"
                >
                  <RotateCcw size={15} />
                </button>

                {busy ? (
                  <button className="bi-control" onClick={stop}>
                    <Square size={14} /> Stop
                  </button>
                ) : (
                  <button
                    className="sql-run-button"
                    onClick={() => void run()}
                    disabled={!statement.trim() || loading}
                  >
                    <Play size={14} /> Run query
                  </button>
                )}

              </div>

            </header>

            <SqlEditor
              value={statement}
              onChange={setStatement}
              onRun={() => void run()}
              disabled={busy}
            />

            <footer className="sql-editor-status">
              <span>{status}</span>
              <span>DuckDB-Wasm · Ctrl + Enter</span>
            </footer>

          </section>

          {error && (
            <div className="sql-error" role="alert">
              <strong>Query error</strong>
              <pre>{error}</pre>
            </div>
          )}

          {result && (
            <>
              <div className="sql-result-meta">
                <span>
                  <Clock size={15} />
                  {result.elapsedMs.toFixed(2)} ms
                </span>

                <span>
                  {result.rows.length.toLocaleString()} returned rows
                </span>

                <span>{result.columns.length} columns</span>
              </div>

              {result.truncated && (
                <p className="sql-result-notice">
                  Results capped at 5,000 rows.
                  Export contains the displayed result set.
                </p>
              )}

              <AnalyticsTable
                title="Query results"
                rows={result.rows}
                columns={result.columns.map(column => ({
                  key: column,
                  label: column,
                }))}
                filename="nexusdw_query_results.csv"
                note="Browser-local analytical execution"
              />
            </>
          )}

          {!result && !error && !busy && (
            <div className="sql-empty-result">
              <Terminal size={25} />
              <p>Run a query to view results.</p>
            </div>
          )}

          <p className="workspace-disclosure">
            Read-only analytical workspace. Queries execute
            locally over published Parquet exports, not the
            private PostgreSQL warehouse.
          </p>

        </div>
      </div>
    </div>
  )
}
""")

# ==========================================================
# 273 - DEVELOPER WORKSPACE STYLING
# ==========================================================

write("styles/developer.css", r"""
.developer-layout {
  display: grid;
  grid-template-columns: 255px minmax(0, 1fr);
  gap: 24px;
  align-items: start;
}

.dataset-sidebar {
  min-width: 0;
  padding: 15px;
  border: 1px solid var(--border);
  border-radius: 9px;
  background: var(--background);
}

.developer-sidebar-title {
  display: flex;
  align-items: center;
  gap: 9px;
  font-size: 13px;
  font-weight: 500;
  padding: 5px 3px 17px;
}

.developer-sidebar-title span {
  margin-left: auto;
  color: var(--text-muted);
  font-size: 11px;
}

.developer-search {
  display: flex;
  align-items: center;
  gap: 8px;
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 9px;
  color: var(--text-muted);
  margin-bottom: 14px;
}

.developer-search input {
  width: 100%;
  min-width: 0;
  border: 0;
  background: transparent;
  outline: none;
  color: var(--foreground);
  font-size: 11px;
}

.developer-select {
  width: 100%;
  padding: 9px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 6px;
  font-size: 11px;
  margin-bottom: 14px;
}

.dataset-list {
  display: flex;
  flex-direction: column;
  gap: 3px;
  max-height: 70vh;
  overflow-y: auto;
}

.dataset-list-item {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 10px 8px;
  border-radius: 5px;
  color: var(--text-secondary);
  font-size: 11px;
  text-align: left;
}

.dataset-list-item svg {
  flex-shrink: 0;
}

.dataset-list-item span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dataset-list-item:hover,
.dataset-list-item.active {
  color: var(--foreground);
  background: var(--surface-active);
}

.dataset-detail,
.sql-main {
  min-width: 0;
}

.dataset-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 15px;
  margin-bottom: 22px;
}

.dataset-type {
  font-size: 11px;
  color: var(--text-muted);
  margin-bottom: 8px;
}

.dataset-heading h2 {
  font-family: var(--font-code);
  font-size: clamp(15px, 2vw, 23px);
  font-weight: 500;
  overflow-wrap: anywhere;
}

.dataset-metadata {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  border: 1px solid var(--border);
  border-radius: 8px;
}

.dataset-metadata > div {
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}

.dataset-metadata > div + div {
  border-left: 1px solid var(--border);
}

.dataset-metadata span {
  font-size: 11px;
  color: var(--text-muted);
}

.dataset-metadata strong {
  font-size: 23px;
  font-weight: 550;
  letter-spacing: -.04em;
}

.dataset-provenance {
  color: var(--text-secondary);
  font-size: 12px;
  margin-top: 17px;
}

.dataset-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin: 18px 0;
}

.developer-tabs {
  display: flex;
  gap: 24px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 20px;
}

.developer-tabs button {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 0;
  font-size: 12px;
  color: var(--text-muted);
  border-bottom: 2px solid transparent;
}

.developer-tabs button.active {
  border-bottom-color: var(--foreground);
  color: var(--foreground);
}

.schema-list {
  border: 1px solid var(--border);
  border-radius: 8px;
  overflow: hidden;
}

.schema-list > div {
  display: grid;
  grid-template-columns: 35px minmax(0, 1fr) 80px;
  padding: 13px 17px;
  gap: 12px;
  font-size: 12px;
}

.schema-list > div + div {
  border-top: 1px solid var(--border);
}

.schema-list small,
.schema-list span {
  color: var(--text-muted);
}

.schema-list p {
  padding: 17px;
  font-size: 11px;
  color: var(--text-muted);
}

.sql-sidebar-tabs {
  display: flex;
  gap: 5px;
  margin-bottom: 18px;
}

.sql-sidebar-tabs button {
  flex: 1;
  display: grid;
  place-items: center;
  padding: 10px;
  border-radius: 5px;
  color: var(--text-muted);
}

.sql-sidebar-tabs button.active {
  background: var(--surface-active);
  color: var(--foreground);
}

.sql-schema-columns {
  display: flex;
  flex-direction: column;
  gap: 9px;
  padding: 12px 0 12px 25px;
  color: var(--text-muted);
  font-size: 10px;
}

.sql-template-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.sql-template-list button {
  display: flex;
  flex-direction: column;
  text-align: left;
  gap: 6px;
  padding: 12px 8px;
  border-radius: 5px;
  font-size: 11px;
  overflow: hidden;
}

.sql-template-list button:hover {
  background: var(--surface-hover);
}

.sql-template-list small {
  color: var(--text-muted);
  font-size: 10px;
}

.sql-editor-panel {
  border: 1px solid var(--border);
  border-radius: 9px;
  overflow: hidden;
}

.sql-editor-toolbar,
.sql-editor-status {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 17px;
}

.sql-editor-toolbar {
  border-bottom: 1px solid var(--border);
}

.sql-editor-title,
.sql-editor-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12px;
}

.sql-run-button {
  background: var(--foreground);
  color: var(--background);
  border-radius: 6px;
  padding: 10px 15px;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  font-weight: 550;
}

.sql-run-button:hover:not(:disabled) {
  opacity: .8;
}

.sql-editor-status {
  border-top: 1px solid var(--border);
  color: var(--text-muted);
  font-size: 10px;
}

.sql-result-meta {
  display: flex;
  align-items: center;
  gap: 22px;
  flex-wrap: wrap;
  padding: 24px 0 16px;
  color: var(--text-secondary);
  font-size: 12px;
}

.sql-result-meta span {
  display: flex;
  align-items: center;
  gap: 7px;
}

.sql-result-notice {
  color: var(--text-muted);
  font-size: 11px;
  margin-bottom: 14px;
}

.sql-empty-result {
  padding: 55px 20px;
  display: flex;
  align-items: center;
  flex-direction: column;
  gap: 15px;
  color: var(--text-muted);
  font-size: 12px;
}

.sql-error {
  margin-top: 20px;
  border: 1px solid var(--border);
  padding: 18px;
  border-radius: 8px;
}

.sql-error strong {
  font-size: 13px;
}

.sql-error pre {
  font-size: 11px;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  color: var(--text-secondary);
  margin-top: 12px;
}

@media (max-width: 1100px) {
  .developer-layout {
    grid-template-columns: minmax(0, 1fr);
  }

  .dataset-list {
    max-height: 240px;
  }
}

@media (max-width: 600px) {
  .dataset-metadata > div {
    padding: 12px;
  }

  .dataset-metadata strong {
    font-size: 17px;
  }

  .sql-editor-status {
    flex-wrap: wrap;
  }
}
""")

# ==========================================================
# 274 - CONNECT MODULE ROUTES
# ==========================================================

path = SRC / "pages/Workspace.tsx"
content = path.read_text(encoding="utf-8-sig")

imports = """
import DataExplorer from './workspace/DataExplorer'
import { lazy, Suspense } from 'react'
import '../styles/developer.css'

const SQLWorkspace = lazy(
  () => import('./workspace/SQLWorkspace')
)
"""

if "import DataExplorer" not in content:
    # Keep component declaration after the import statements.
    content = imports + "\n" + content

old = ": <ModulePreview />"

new = """: item.path === '/workspace/explorer'
                        ? <DataExplorer />
                        : item.path === '/workspace/sql'
                          ? <Suspense fallback={
                              <div className="workspace-data-state">
                                Loading SQL workspace...
                              </div>
                            }>
                              <SQLWorkspace />
                            </Suspense>
                          : <ModulePreview />"""

if old not in content:
    raise RuntimeError(
        "Expected workspace route structure not found"
    )

content = content.replace(old, new, 1)

path.write_text(content, encoding="utf-8")

print("CONNECTED: Data Explorer")
print("CONNECTED: SQL Workspace")

# ==========================================================
# 275 - VALIDATE PUBLIC ANALYTICAL DATASETS
# ==========================================================

catalog = json.loads(
    (WEB / "public/data/catalog.json")
    .read_text(encoding="utf-8-sig")
)

import hashlib
import re

for dataset in catalog["datasets"]:
    name = dataset["name"]

    assert re.fullmatch(
        r"[a-z][a-z0-9_]*", name
    ), name

    path = (
        WEB / "public" /
        dataset["parquet"]["url"].lstrip("/")
    )

    assert path.is_file(), path

    assert path.stat().st_size == (
        dataset["parquet"]["size_bytes"]
    ), name

    digest = hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

    assert digest == dataset["parquet"]["sha256"], name

    print(f"VALIDATED: {name}")

assert not any(
    "rfm" in item["name"].lower()
    for item in catalog["datasets"]
)

summary = {
    "project": "NexusDW",
    "steps": "261-275",
    "data_explorer": "generated",
    "sql_workspace": "generated",
    "query_engine": "DuckDB-Wasm",
    "sql_editor": "CodeMirror 6",
    "published_datasets": len(catalog["datasets"]),
    "query_templates": 12,
    "query_result_limit": 5000,
    "query_execution_timeout_seconds": 20,
    "query_history_limit": 25,
    "wasm_assets": "locally bundled",
    "private_postgres_exposed": False,
    "customer_rfm_excluded": True,
    "browser_runtime_verified": False,
    "backup": str(BACKUP)
}

(ROOT / "reports/web_sql_workspace.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("=" * 75)
print("NEXUSDW SQL WORKSPACE GENERATED")
print("=" * 75)
print(f"Published datasets: {len(catalog['datasets'])}")
print("Dataset integrity: PASSED")
print("Data explorer: CREATED")
print("DuckDB-Wasm integration: CREATED")
print("SQL editor: CREATED")
print("Analytical query templates: 12")
print("Query history: CREATED")
print("CSV and Parquet downloads: CREATED")
print("Result pagination: CREATED")
print("Monochrome styling: PRESERVED")
print(f"Backup: {BACKUP}")
