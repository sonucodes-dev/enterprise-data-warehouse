from pathlib import Path
from datetime import datetime, timezone
import csv
import json
import shutil

ROOT = Path.cwd()
WEB = ROOT / "apps/web"
SRC = WEB / "src"
PUBLIC = WEB / "public/data/engineering"

BACKUP = (
    ROOT / "data/processed/web_source_backups"
    / ("engineering_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
)

shutil.copytree(SRC, BACKUP)
PUBLIC.mkdir(parents=True, exist_ok=True)

def write(relative, content):
    path = SRC / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")
    print(f"CREATED: {relative}")

def export(name, content):
    path = PUBLIC / (name + ".json")
    path.write_text(
        json.dumps(content, indent=2, default=str),
        encoding="utf-8"
    )
    print(f"EXPORTED: {path.name}")

def read_json(path):
    return path.read_text(encoding="utf-8-sig")

print("=" * 80)
print("NEXUSDW ENGINEERING WORKSPACE")
print("=" * 80)

# ==========================================================
# ENGINEERING EVIDENCE EXPORT
# ==========================================================

from sqlalchemy import text
from src.utils.database import get_engine

engine = get_engine()

pipeline_runs = []
warehouse_tables = []

try:
    with engine.connect() as connection:

        result = connection.execute(text("""
            SELECT
                pipeline_name,
                status,
                started_at,
                completed_at,
                records_read,
                records_loaded,
                records_rejected,
                records_skipped
            FROM audit.pipeline_runs
            ORDER BY started_at DESC
            LIMIT 100
        """))

        for row in result.mappings():
            record = dict(row)

            start = record.get("started_at")
            end = record.get("completed_at")

            record["duration_seconds"] = (
                round((end - start).total_seconds(), 3)
                if start and end else None
            )

            pipeline_runs.append(record)

        result = connection.execute(text("""
            SELECT
                table_schema,
                table_name,
                table_type
            FROM information_schema.tables
            WHERE table_schema IN (
                'bronze', 'silver', 'gold',
                'marts', 'audit', 'quarantine'
            )
            ORDER BY table_schema, table_name
        """))

        warehouse_tables = [
            dict(row) for row in result.mappings()
        ]

finally:
    engine.dispose()

export("pipelines", {
    "source": "Recorded PostgreSQL audit history",
    "exported_at": datetime.now(timezone.utc).isoformat(),
    "runs": pipeline_runs,
})

export("architecture", {
    "tables": warehouse_tables,
    "layers": [
        {
            "name": "Sources",
            "description": "Historical retail and simulated operational records"
        },
        {
            "name": "Bronze",
            "description": "Source-aligned ingestion and raw lineage"
        },
        {
            "name": "Silver",
            "description": "Validated and standardized records"
        },
        {
            "name": "Gold",
            "description": "Dimensional warehouse and business facts"
        },
        {
            "name": "Marts",
            "description": "Business-ready analytical aggregates"
        }
    ]
})

# ==========================================================
# DATA QUALITY EVIDENCE
# ==========================================================

quality_path = ROOT / "reports/data_quality/export_validation.json"
dbt_path = ROOT / "dbt/target/run_results.json"

quality = json.loads(read_json(quality_path))
dbt = json.loads(read_json(dbt_path))

tests = []

for result in dbt.get("results", []):
    unique_id = result.get("unique_id", "")

    if not unique_id.startswith("test."):
        continue

    tests.append({
        "test": unique_id.split(".")[-1],
        "status": result.get("status"),
        "execution_seconds": result.get("execution_time"),
        "failures": result.get("failures"),
    })

allowed_quality_fields = [
    "status",
    "datasets_validated",
    "files_validated",
    "analytical_rows_validated",
    "cross_format_cell_comparisons",
    "executive_kpis_validated",
]

export("quality", {
    "export_validation": {
        key: quality.get(key)
        for key in allowed_quality_fields
    },
    "dbt_tests": tests,
    "tests_total": len(tests),
    "tests_passed": sum(
        str(test["status"]).lower() == "pass"
        for test in tests
    ),
    "source": "Recorded dbt and export validation artifacts"
})

# ==========================================================
# BENCHMARK EVIDENCE
# ==========================================================

benchmark_path = ROOT / "docs/benchmarks/benchmark_summary.csv"

with benchmark_path.open(
    encoding="utf-8-sig", newline=""
) as file:
    benchmarks = list(csv.DictReader(file))

export("benchmarks", {
    "source": "Recorded local PostgreSQL benchmarks",
    "methodology": (
        "Five measured warm-cache executions per variant. "
        "Gold and mart query results were checked for equivalence. "
        "Server execution time only."
    ),
    "rows": benchmarks
})

# ==========================================================
# SHARED ENGINEERING DATA HOOK
# ==========================================================

write("hooks/useEngineering.ts", r"""
import { useEffect, useState } from 'react'

export function useEngineering<T>(name: string) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    setData(null)
    setError('')

    fetch(
      import.meta.env.BASE_URL +
      'data/engineering/' + name + '.json',
      { signal: controller.signal },
    )
      .then(response => {
        if (!response.ok) {
          throw new Error('Engineering evidence unavailable')
        }

        return response.json() as Promise<T>
      })
      .then(setData)
      .catch(error => {
        if (!controller.signal.aborted) {
          setError(String(error.message ?? error))
        }
      })

    return () => controller.abort()
  }, [name])

  return {
    data,
    error,
    loading: !data && !error,
  }
}
""")

# ==========================================================
# 276-278 - INTERACTIVE ARCHITECTURE
# ==========================================================

write("pages/workspace/Architecture.tsx", r"""
import { useState } from 'react'

import {
  Database,
  Layers,
  ArrowRight,
  Table2,
  ShieldCheck,
} from 'lucide-react'

import PageHeader from '../../components/ui/PageHeader'
import DataState from '../../components/ui/DataState'
import { useEngineering } from '../../hooks/useEngineering'

interface WarehouseTable {
  table_schema: string
  table_name: string
  table_type: string
}

interface Evidence {
  tables: WarehouseTable[]
  layers: {
    name: string
    description: string
  }[]
}

export default function Architecture() {
  const { data, loading, error } =
    useEngineering<Evidence>('architecture')

  const [selected, setSelected] = useState('gold')
  const [search, setSearch] = useState('')

  const tables = data?.tables.filter(table =>
    table.table_schema === selected &&
    table.table_name.toLowerCase()
      .includes(search.toLowerCase())
  ) ?? []

  return (
    <div className="workspace-page animate-appear">

      <PageHeader
        title="Architecture"
        subtitle="Every layer of the warehouse."
      />

      <DataState loading={loading} error={error} />

      {data && (
        <>
          <div className="eng-flow">
            {data.layers.map((layer, index) => (
              <div className="eng-flow-item" key={layer.name}>

                <button
                  className={
                    'eng-node ' +
                    (selected === layer.name.toLowerCase()
                      ? 'active' : '')
                  }
                  onClick={() => {
                    setSelected(layer.name.toLowerCase())
                    setSearch('')
                  }}
                >
                  <Layers size={21} />
                  <strong>{layer.name}</strong>
                  <span>{layer.description}</span>
                </button>

                {index < data.layers.length - 1 && (
                  <ArrowRight
                    size={17}
                    className="eng-flow-arrow"
                  />
                )}

              </div>
            ))}
          </div>

          <div className="eng-connected-services">
            <span><ShieldCheck size={16} /> Validation</span>
            <span><Database size={16} /> PostgreSQL</span>
            <span><Layers size={16} /> dbt transformations</span>
          </div>

          <div className="eng-schema-tabs">
            {[
              'sources', 'bronze', 'silver', 'gold',
              'marts', 'audit', 'quarantine',
            ].map(schema => (
              <button
                key={schema}
                className={selected === schema ? 'active' : ''}
                onClick={() => {
                  setSelected(schema)
                  setSearch('')
                }}
              >
                {schema}
              </button>
            ))}
          </div>

          <section className="analysis-panel">

            <header className="eng-panel-heading">
              <div>
                <h2>{selected}</h2>
                <p>{tables.length} matching warehouse objects</p>
              </div>

              {selected !== 'sources' && (
                <input
                  className="eng-input"
                  placeholder="Find table..."
                  aria-label="Find warehouse table"
                  value={search}
                  onChange={e => setSearch(e.target.value)}
                />
              )}
            </header>

            {selected === 'sources' ? (
              <div className="eng-object-grid">
                {[
                  ['Online Retail II', 'Historical retail · UCI'],
                  ['Inventory', 'Simulated · 200,000 movements'],
                  ['Logistics', 'Simulated · 150,000 events'],
                  ['Finance', 'Simulated · 100,000 records'],
                  ['Procurement', 'Simulated · 50,000 orders'],
                ].map(([name, detail]) => (
                  <div className="eng-object" key={name}>
                    <Database size={18} />
                    <strong>{name}</strong>
                    <span>{detail}</span>
                  </div>
                ))}
              </div>
            ) : (
              <div className="eng-object-grid">
                {tables.map(table => (
                  <div
                    className="eng-object"
                    key={table.table_name}
                  >
                    <Table2 size={17} />
                    <code>{table.table_name}</code>
                    <span>{table.table_type}</span>
                  </div>
                ))}
              </div>
            )}

            {selected !== 'sources' && !tables.length && (
              <p className="eng-empty">No matching objects.</p>
            )}

          </section>

          <p className="workspace-disclosure">
            Architecture reflects the exported local warehouse
            inventory. Private database access is not exposed.
          </p>
        </>
      )}
    </div>
  )
}
""")

# ==========================================================
# 279-281 - PIPELINE MONITORING
# ==========================================================

write("pages/workspace/Pipelines.tsx", r"""
import { useState } from 'react'

import {
  CheckCircle,
  Clock,
  Workflow,
} from 'lucide-react'

import PageHeader from '../../components/ui/PageHeader'
import MetricCard from '../../components/ui/MetricCard'
import DataState from '../../components/ui/DataState'
import AnalyticsTable from '../../components/ui/AnalyticsTable'

import { useEngineering } from '../../hooks/useEngineering'
import type { DataRow } from '../../types/catalog'

interface Evidence {
  source: string
  exported_at: string
  runs: DataRow[]
}

export default function Pipelines() {
  const { data, loading, error } =
    useEngineering<Evidence>('pipelines')

  const [status, setStatus] = useState('all')

  const runs = data?.runs ?? []

  const successful = runs.filter(row =>
    ['success', 'succeeded', 'completed', 'passed']
      .includes(String(row.status).toLowerCase())
  )

  const failed = runs.filter(row =>
    ['failed', 'error']
      .includes(String(row.status).toLowerCase())
  )

  const statuses = [
    ...new Set(runs.map(row => String(row.status))),
  ].sort()

  const filtered = runs.filter(row =>
    status === 'all' || String(row.status) === status
  )

  return (
    <div className="workspace-page animate-appear">

      <PageHeader
        title="Pipelines"
        subtitle="Recorded execution history."
        actions={
          <span className="workspace-date-label">
            <Clock size={14} /> Snapshot
          </span>
        }
      />

      <DataState loading={loading} error={error} />

      {data && (
        <>
          <div className="eng-metrics">
            <MetricCard
              label="Recorded runs"
              value={String(runs.length)}
            />

            <MetricCard
              label="Successful runs"
              value={String(successful.length)}
              condition={successful.length ? 'positive' : 'neutral'}
            />

            <MetricCard
              label="Failed runs"
              value={String(failed.length)}
              condition={failed.length ? 'negative' : 'neutral'}
            />
          </div>

          <section className="analysis-panel eng-spacing">

            <h2 className="eng-title">Pipeline sequence</h2>

            <div className="eng-pipeline-sequence">
              {[
                'Source validation',
                'Bronze ingestion',
                'Silver transformation',
                'Gold warehouse',
                'dbt build',
                'Export validation',
              ].map((stage, index) => (
                <div key={stage}>
                  <span className="eng-stage-number">
                    {String(index + 1).padStart(2, '0')}
                  </span>

                  <Workflow size={17} />
                  <strong>{stage}</strong>
                </div>
              ))}
            </div>

          </section>

          <div className="eng-toolbar">
            <label>
              Execution status
              <select
                className="eng-input"
                value={status}
                onChange={e => setStatus(e.target.value)}
              >
                <option value="all">All statuses</option>

                {statuses.map(value => (
                  <option key={value}>{value}</option>
                ))}
              </select>
            </label>
          </div>

          <AnalyticsTable
            title="Execution history"
            rows={filtered}
            columns={[
              { key: 'pipeline_name', label: 'Pipeline' },
              { key: 'status', label: 'Status' },
              { key: 'started_at', label: 'Started' },
              {
                key: 'duration_seconds',
                label: 'Duration (s)',
                format: 'decimal',
              },
              {
                key: 'records_read',
                label: 'Read',
                format: 'number',
              },
              {
                key: 'records_loaded',
                label: 'Loaded',
                format: 'number',
              },
              {
                key: 'records_rejected',
                label: 'Rejected',
                format: 'number',
              },
              {
                key: 'records_skipped',
                label: 'Skipped',
                format: 'number',
              },
            ]}
            filename="nexusdw_pipeline_history.csv"
            note="Latest 100 recorded audit entries"
          />

          <div className="workspace-disclosure eng-inline">
            <CheckCircle size={15} />
            Exported {new Date(data.exported_at).toLocaleString()}.
            Not a live scheduler or monitoring service.
          </div>
        </>
      )}

    </div>
  )
}
""")

# ==========================================================
# 282-283 - DATA QUALITY CENTER
# ==========================================================

write("pages/workspace/DataQuality.tsx", r"""
import { useState } from 'react'
import { ShieldCheck } from 'lucide-react'

import PageHeader from '../../components/ui/PageHeader'
import MetricCard from '../../components/ui/MetricCard'
import DataState from '../../components/ui/DataState'
import AnalyticsTable from '../../components/ui/AnalyticsTable'

import { useEngineering } from '../../hooks/useEngineering'
import type { DataRow } from '../../types/catalog'

interface Evidence {
  export_validation: DataRow
  dbt_tests: DataRow[]
  tests_total: number
  tests_passed: number
  source: string
}

export default function DataQuality() {
  const { data, loading, error } =
    useEngineering<Evidence>('quality')

  const [filter, setFilter] = useState('all')

  const tests = data?.dbt_tests ?? []

  const filtered = tests.filter(test =>
    filter === 'all' ||
    (
      filter === 'passed'
        ? String(test.status).toLowerCase() === 'pass'
        : String(test.status).toLowerCase() !== 'pass'
    )
  )

  const count = (key: string) => {
    const raw = data?.export_validation[key]

    return raw === null || raw === undefined
      ? '—'
      : Number(raw).toLocaleString('en-GB')
  }

  return (
    <div className="workspace-page animate-appear">

      <PageHeader
        title="Data quality"
        subtitle="Evidence behind every result."
      />

      <DataState loading={loading} error={error} />

      {data && (
        <>
          <div className="eng-metrics four">

            <MetricCard
              label="Passed dbt tests"
              value={`${data.tests_passed}/${data.tests_total}`}
              condition={
                data.tests_total > 0 &&
                data.tests_passed === data.tests_total
                  ? 'positive' : 'neutral'
              }
            />

            <MetricCard
              label="Verified export files"
              value={count('files_validated')}
            />

            <MetricCard
              label="Cross-format checks"
              value={count('cross_format_cell_comparisons')}
            />

            <MetricCard
              label="KPI validations"
              value={count('executive_kpis_validated')}
            />

          </div>

          <section className="analysis-panel eng-spacing">

            <header className="eng-panel-heading">
              <div className="eng-inline">
                <ShieldCheck size={22} />

                <div>
                  <h2>Export validation</h2>
                  <p>Recorded analytical integrity checks</p>
                </div>
              </div>

              <strong>
                {String(data.export_validation.status ?? 'Unknown')}
              </strong>
            </header>

            {[
              ['Datasets validated', 'datasets_validated'],
              ['Files validated', 'files_validated'],
              ['Analytical rows', 'analytical_rows_validated'],
              ['Cross-format comparisons', 'cross_format_cell_comparisons'],
              ['Executive KPI checks', 'executive_kpis_validated'],
            ].map(([label, key]) => (
              <div className="eng-evidence-row" key={key}>
                <span>{label}</span>
                <strong>{count(key)}</strong>
              </div>
            ))}

          </section>

          <div className="eng-toolbar">
            {[
              ['all', 'All tests'],
              ['passed', 'Passed'],
              ['other', 'Non-passing'],
            ].map(([value, label]) => (
              <button
                key={value}
                className={
                  'bi-control ' +
                  (filter === value ? 'eng-selected' : '')
                }
                onClick={() => setFilter(value)}
              >
                {label}
              </button>
            ))}
          </div>

          <AnalyticsTable
            title="dbt test results"
            rows={filtered}
            columns={[
              { key: 'test', label: 'Test' },
              { key: 'status', label: 'Result' },
              { key: 'failures', label: 'Failures', format: 'number' },
              {
                key: 'execution_seconds',
                label: 'Duration (s)',
                format: 'decimal',
              },
            ]}
            filename="nexusdw_dbt_tests.csv"
            note="Recorded dbt execution artifact"
          />

          <p className="workspace-disclosure">
            Results describe the captured local validation run.
            They do not indicate continuous production monitoring.
          </p>
        </>
      )}
    </div>
  )
}
""")

# ==========================================================
# 284-285 - PERFORMANCE LABORATORY
# ==========================================================

write("pages/workspace/Performance.tsx", r"""
import { useState } from 'react'

import PageHeader from '../../components/ui/PageHeader'
import MetricCard from '../../components/ui/MetricCard'
import ChartPanel from '../../components/ui/ChartPanel'
import DataState from '../../components/ui/DataState'
import AnalyticsTable from '../../components/ui/AnalyticsTable'
import BusinessChart from '../../components/charts/BusinessChart'

import { useEngineering } from '../../hooks/useEngineering'
import type { DataRow } from '../../types/catalog'

interface Evidence {
  rows: DataRow[]
  source: string
  methodology: string
}

function findColumn(
  columns: string[],
  patterns: RegExp[],
) {
  return patterns
    .map(pattern => columns.find(key => pattern.test(key)))
    .find(Boolean)
}

export default function Performance() {
  const { data, loading, error } =
    useEngineering<Evidence>('benchmarks')

  const [selected, setSelected] = useState('')

  const raw = data?.rows ?? []
  const fields = Object.keys(raw[0] ?? {})

  const scenario = findColumn(fields, [
    /^scenario$/,
    /^benchmark$/,
    /^benchmark_name$/,
    /^query_name$/,
    /scenario/i,
    /benchmark/i,
  ])

  const gold = findColumn(fields, [
    /gold.*median/i,
    /baseline.*median/i,
  ])

  const mart = findColumn(fields, [
    /mart.*median/i,
    /optimized.*median/i,
  ])

  const speedup = findColumn(fields, [
    /speedup/i,
    /speed_up/i,
  ])

  const rows: DataRow[] = raw.map(row => {
    const g = gold ? Number(row[gold]) : NaN
    const m = mart ? Number(row[mart]) : NaN

    const ratio = speedup
      ? Number(row[speedup])
      : m > 0 ? g / m : NaN

    return {
      scenario: scenario ? String(row[scenario]) : 'Unknown',
      gold_ms: Number.isFinite(g) ? g : null,
      mart_ms: Number.isFinite(m) ? m : null,
      speedup: Number.isFinite(ratio) ? ratio : null,
    }
  })

  const valid = Boolean(scenario && gold && mart)

  const chosen = rows.find(
    row => row.scenario === selected
  ) ?? rows[0]

  const speeds = rows
    .filter(row => row.speedup !== null)
    .map(row => Number(row.speedup))

  const maximum = speeds.length
    ? Math.max(...speeds) : NaN

  return (
    <div className="workspace-page animate-appear">

      <PageHeader
        title="Performance lab"
        subtitle="Measured warehouse optimization."
      />

      <DataState loading={loading} error={error} />

      {data && (
        <>
          <div className="eng-metrics">

            <MetricCard
              label="Benchmark scenarios"
              value={String(raw.length)}
            />

            <MetricCard
              label="Maximum observed speedup"
              value={
                Number.isFinite(maximum)
                  ? maximum.toLocaleString(
                      'en-GB',
                      { maximumFractionDigits: 2 },
                    ) + '×'
                  : '—'
              }
            />

            <MetricCard
              label="Benchmark environment"
              value="Local"
              detail="Warm-cache execution"
            />

          </div>

          {!valid && (
            <p className="workspace-data-state" role="alert">
              Benchmark column names require mapping.
              Original evidence is available below.
            </p>
          )}

          {valid && (
            <>
              <div className="eng-toolbar">
                <label>
                  Benchmark scenario

                  <select
                    className="eng-input"
                    value={String(chosen?.scenario ?? '')}
                    onChange={e => setSelected(e.target.value)}
                  >
                    {rows.map(row => (
                      <option key={String(row.scenario)}>
                        {String(row.scenario)}
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <div className="eng-metrics">

                <MetricCard
                  label="Gold median"
                  value={
                    chosen?.gold_ms === null ||
                    chosen?.gold_ms === undefined
                      ? '—'
                      : Number(chosen.gold_ms).toFixed(3) + ' ms'
                  }
                />

                <MetricCard
                  label="Mart median"
                  value={
                    chosen?.mart_ms === null ||
                    chosen?.mart_ms === undefined
                      ? '—'
                      : Number(chosen.mart_ms).toFixed(3) + ' ms'
                  }
                />

                <MetricCard
                  label="Observed speedup"
                  value={
                    chosen?.speedup === null ||
                    chosen?.speedup === undefined
                      ? '—'
                      : Number(chosen.speedup).toFixed(2) + '×'
                  }
                  condition={
                    Number(chosen?.speedup) > 1
                      ? 'positive' : 'neutral'
                  }
                />

              </div>

              <div className="bi-chart-grid eng-spacing">

                <ChartPanel title="Gold execution time">
                  <BusinessChart
                    rows={rows}
                    category="scenario"
                    series={[{
                      field: 'gold_ms',
                      label: 'Median (ms)',
                      color: 'var(--chart-primary)',
                    }]}
                    kind="horizontal"
                    valueFormat="decimal"
                  />
                </ChartPanel>

                <ChartPanel title="Mart execution time">
                  <BusinessChart
                    rows={rows}
                    category="scenario"
                    series={[{
                      field: 'mart_ms',
                      label: 'Median (ms)',
                      color: 'var(--chart-secondary)',
                    }]}
                    kind="horizontal"
                    valueFormat="decimal"
                  />
                </ChartPanel>

                <ChartPanel
                  title="Observed speedup"
                  subtitle="Higher is faster"
                >
                  <BusinessChart
                    rows={rows}
                    category="scenario"
                    series={[{
                      field: 'speedup',
                      label: 'Speedup (×)',
                      color: 'var(--chart-tertiary)',
                    }]}
                    kind="horizontal"
                    valueFormat="decimal"
                  />
                </ChartPanel>

                <ChartPanel title="Selected benchmark">
                  <BusinessChart
                    rows={[
                      { variant: 'Gold', ms: chosen?.gold_ms ?? null },
                      { variant: 'Mart', ms: chosen?.mart_ms ?? null },
                    ]}
                    category="variant"
                    series={[{
                      field: 'ms',
                      label: 'Median (ms)',
                      color: 'var(--chart-primary)',
                    }]}
                    kind="bar"
                    valueFormat="decimal"
                  />
                </ChartPanel>

              </div>
            </>
          )}

          <AnalyticsTable
            title="Benchmark evidence"
            rows={raw}
            columns={fields.map(key => ({ key, label: key }))}
            filename="nexusdw_benchmarks.csv"
          />

          <p className="workspace-disclosure">
            {data.methodology}
            {' '}These are recorded measurements,
            not live browser benchmarks or guaranteed speedups.
          </p>
        </>
      )}
    </div>
  )
}
""")

# ==========================================================
# 286-288 - INTERACTIVE HISTORICAL REPLAY
# ==========================================================

write("pages/workspace/HistoricalReplay.tsx", r"""
import { useEffect, useState } from 'react'
import { Play, Pause, RotateCcw } from 'lucide-react'

import PageHeader from '../../components/ui/PageHeader'
import MetricCard from '../../components/ui/MetricCard'
import ChartPanel from '../../components/ui/ChartPanel'
import DataState from '../../components/ui/DataState'
import BusinessChart from '../../components/charts/BusinessChart'

import { useDatasets } from '../../hooks/useDatasets'
import { sum, ratio, format } from '../../lib/analytics'

export default function HistoricalReplay() {
  const { rows, loading, error } = useDatasets([
    'mart_sales_monthly',
    'mart_logistics_monthly',
    'mart_finance_monthly',
  ])

  const [index, setIndex] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState(1000)

  const sales = rows('mart_sales_monthly')
  const logistics = rows('mart_logistics_monthly')
  const finance = rows('mart_finance_monthly')

  const months = [...new Set(
    sales.map(row => String(row.year_month))
  )].sort()

  const max = Math.max(0, months.length - 1)

  const month = months[Math.min(index, max)] ?? ''

  useEffect(() => {
    if (!playing || !months.length) return

    const timer = window.setInterval(() => {
      setIndex(previous => Math.min(previous + 1, max))
    }, speed)

    return () => window.clearInterval(timer)
  }, [playing, max, speed, months.length])

  useEffect(() => {
    if (index >= max) setPlaying(false)
  }, [index, max])

  const cumulative = (data: typeof sales) =>
    data.filter(row => String(row.year_month) <= month)

  const salesHistory = cumulative(sales)
  const logisticsHistory = cumulative(logistics)
  const financeHistory = cumulative(finance)

  const currentSales = sales.filter(
    row => String(row.year_month) === month
  )

  return (
    <div className="workspace-page animate-appear">

      <PageHeader
        title="Historical replay"
        subtitle="Explore the warehouse through time."
      />

      <DataState loading={loading} error={error} />

      {!loading && !error && months.length > 0 && (
        <>
          <section className="analysis-panel replay-controls">

            <div className="replay-heading">
              <div>
                <span>Historical reporting month</span>
                <h2>{month}</h2>
              </div>

              <span>
                {index + 1} / {months.length}
              </span>
            </div>

            <input
              type="range"
              min={0}
              max={max}
              value={index}
              aria-label="Historical reporting month"
              onChange={e => {
                setPlaying(false)
                setIndex(Number(e.target.value))
              }}
            />

            <div className="replay-endpoints">
              <span>{months[0]}</span>
              <span>{months[max]}</span>
            </div>

            <div className="replay-buttons">

              <button
                className="sql-run-button"
                onClick={() => {
                  if (!playing && index >= max) {
                    setIndex(0)
                  }
                  setPlaying(value => !value)
                }}
              >
                {playing
                  ? <Pause size={15} />
                  : <Play size={15} />}

                {playing ? 'Pause' : 'Play replay'}
              </button>

              <button
                className="bi-control"
                onClick={() => {
                  setPlaying(false)
                  setIndex(0)
                }}
              >
                <RotateCcw size={15} /> Reset
              </button>

              <select
                className="eng-input"
                aria-label="Replay speed"
                value={speed}
                onChange={e => setSpeed(Number(e.target.value))}
              >
                <option value={2000}>0.5× speed</option>
                <option value={1000}>1× speed</option>
                <option value={500}>2× speed</option>
                <option value={250}>4× speed</option>
              </select>

            </div>

          </section>

          <div className="eng-metrics four">

            <MetricCard
              label="Monthly gross sales"
              value={format(
                sum(currentSales, 'gross_sales'),
                'currency', true,
              )}
            />

            <MetricCard
              label="Cumulative sales"
              value={format(
                sum(salesHistory, 'gross_sales'),
                'currency', true,
              )}
            />

            <MetricCard
              label="Cumulative shipments"
              value={format(
                sum(logisticsHistory, 'shipments'),
              )}
            />

            <MetricCard
              label="Cumulative on-time rate"
              value={format(
                ratio(
                  sum(logisticsHistory, 'on_time_shipments'),
                  sum(logisticsHistory, 'shipments'),
                ),
                'percent',
              )}
            />

          </div>

          <div className="bi-chart-grid">

            <ChartPanel title="Historical sales progression">
              <BusinessChart
                rows={salesHistory}
                category="year_month"
                series={[{
                  field: 'gross_sales',
                  label: 'Gross sales',
                  color: 'var(--chart-primary)',
                }]}
                kind="line"
                valueFormat="currency"
              />
            </ChartPanel>

            <ChartPanel title="Simulated shipment progression">
              <BusinessChart
                rows={logisticsHistory}
                category="year_month"
                series={[
                  {
                    field: 'on_time_shipments',
                    label: 'On time',
                    color: 'var(--chart-positive)',
                  },
                  {
                    field: 'late_shipments',
                    label: 'Late',
                    color: 'var(--chart-negative)',
                  },
                ]}
                kind="bar"
              />
            </ChartPanel>

            <ChartPanel title="Simulated expense progression">
              <BusinessChart
                rows={financeHistory}
                category="year_month"
                series={[{
                  field: 'simulated_expenses',
                  label: 'Expenses',
                  color: 'var(--chart-primary)',
                }]}
                kind="bar"
                valueFormat="currency"
              />
            </ChartPanel>

            <ChartPanel title="Simulated ledger progression">
              <BusinessChart
                rows={financeHistory}
                category="year_month"
                series={[{
                  field: 'net_ledger_amount',
                  label: 'Net ledger',
                  color: 'var(--chart-negative)',
                }]}
                kind="line"
                valueFormat="currency"
              />
            </ChartPanel>

          </div>

          <p className="workspace-disclosure">
            Replay progressively reveals recorded monthly aggregates.
            It does not rerun ingestion pipelines, simulate a live
            retailer or represent business profit.
            December 2011 retail data is a partial month.
          </p>
        </>
      )}

    </div>
  )
}
""")

# ==========================================================
# 289-290 - TECHNICAL DOCUMENTATION
# ==========================================================

write("pages/workspace/Documentation.tsx", r"""
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowUpRight, BookOpen } from 'lucide-react'

import PageHeader from '../../components/ui/PageHeader'

const sections = [
  {
    title: 'Project overview',
    text: 'NexusDW is an enterprise data warehouse and intelligence portfolio project.',
    items: [
      'Historical retail analytics',
      'Simulated operational departments',
      'Dimensional warehouse',
      'Browser-based analytical workspace',
    ],
    route: '/workspace',
  },
  {
    title: 'Data sources',
    text: 'Historical retail and simulated operations are explicitly separated.',
    items: [
      'UCI Online Retail II',
      '1,067,371 historical invoice-line records',
      '500,000 simulated operational records',
      'Historical reporting period: December 2009–December 2011',
      'Currency: GBP',
    ],
    route: '/workspace/explorer',
  },
  {
    title: 'Warehouse architecture',
    text: 'Medallion architecture combined with dimensional modeling.',
    items: [
      'Bronze: source-aligned records',
      'Silver: validated and standardized data',
      'Gold: dimensions and fact tables',
      'Marts: analytical aggregates',
      'Audit and quarantine schemas',
    ],
    route: '/workspace/architecture',
  },
  {
    title: 'Data quality',
    text: 'Reproducible tests and analytical validation artifacts.',
    items: [
      'Primary and foreign key validation',
      'Source-to-target reconciliation',
      'dbt data tests',
      'Cross-format export comparisons',
      'Executive KPI regression checks',
    ],
    route: '/workspace/quality',
  },
  {
    title: 'SQL workspace',
    text: 'Browser-local DuckDB analytical execution over published datasets.',
    items: [
      'Published Parquet datasets',
      'Read-only query interface',
      'CTEs and window functions',
      'Query templates and history',
      'Result limits and CSV downloads',
    ],
    route: '/workspace/sql',
  },
  {
    title: 'Performance methodology',
    text: 'Recorded comparisons between Gold warehouse queries and materialized marts.',
    items: [
      'Equivalent analytical results',
      'Warm-cache measurements',
      'Five measured executions per variant',
      'Local PostgreSQL execution times',
      'No guaranteed production speedup',
    ],
    route: '/workspace/performance',
  },
  {
    title: 'Data governance',
    text: 'Public analytical exports are separated from the private warehouse.',
    items: [
      'No database credentials published',
      'Customer-level RFM export excluded',
      'Source provenance preserved',
      'Simulated ledger is not business profit',
      'Historical replay is not live monitoring',
    ],
    route: '/workspace/explorer',
  },
  {
    title: 'Technology stack',
    text: 'An integrated data engineering and analytical frontend stack.',
    items: [
      'Python and SQL',
      'PostgreSQL',
      'dbt',
      'Power BI',
      'Parquet and DuckDB-Wasm',
      'React, TypeScript and Vite',
    ],
    route: '/workspace/architecture',
  },
]

export default function Documentation() {
  const [selected, setSelected] = useState(0)
  const section = sections[selected]

  return (
    <div className="workspace-page animate-appear">

      <PageHeader
        title="Documentation"
        subtitle="Understand how NexusDW works."
      />

      <div className="developer-layout">

        <aside className="dataset-sidebar">
          <div className="developer-sidebar-title">
            <BookOpen size={17} /> Contents
          </div>

          {sections.map((item, index) => (
            <button
              key={item.title}
              className={
                'dataset-list-item ' +
                (selected === index ? 'active' : '')
              }
              onClick={() => setSelected(index)}
            >
              {item.title}
            </button>
          ))}
        </aside>

        <article className="documentation-content">

          <h2>{section.title}</h2>
          <p>{section.text}</p>

          <div className="documentation-items">
            {section.items.map(item => (
              <div key={item}>{item}</div>
            ))}
          </div>

          <Link className="bi-control" to={section.route}>
            Explore module <ArrowUpRight size={15} />
          </Link>

          {selected === 1 && (
            <p className="documentation-source">
              Original source:{' '}
              <a
                href="https://archive.ics.uci.edu/dataset/502/online+retail+ii"
                target="_blank"
                rel="noreferrer"
              >
                UCI Online Retail II
              </a>
            </p>
          )}

          <div className="documentation-pagination">

            <button
              className="bi-control"
              disabled={selected === 0}
              onClick={() => setSelected(value => value - 1)}
            >
              Previous
            </button>

            <span>{selected + 1} / {sections.length}</span>

            <button
              className="bi-control"
              disabled={selected === sections.length - 1}
              onClick={() => setSelected(value => value + 1)}
            >
              Next
            </button>

          </div>

        </article>

      </div>

    </div>
  )
}
""")

# ==========================================================
# MONOCHROME ENGINEERING DESIGN SYSTEM
# ==========================================================

write("styles/engineering.css", r"""
.eng-metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 24px;
}

.eng-metrics.four {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.eng-metrics .metric-card {
  min-width: 0;
}

.eng-metrics .metric-value {
  font-size: clamp(22px, 2.5vw, 32px);
  overflow-wrap: anywhere;
}

.eng-spacing {
  margin-bottom: 28px;
}

.eng-title {
  font-size: 16px;
  font-weight: 550;
  margin-bottom: 22px;
}

.eng-flow {
  display: flex;
  gap: 10px;
  margin: 45px 0;
  align-items: stretch;
}

.eng-flow-item {
  flex: 1;
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 10px;
}

.eng-node {
  width: 100%;
  min-height: 145px;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 12px;
  padding: 18px;
  border: 1px solid var(--border);
  border-radius: 8px;
  text-align: left;
  transition: background 200ms, transform 200ms;
}

.eng-node:hover {
  background: var(--surface-hover);
  transform: translateY(-3px);
}

.eng-node.active {
  background: var(--surface-active);
  border-color: var(--border-strong);
}

.eng-node strong {
  font-size: 15px;
  font-weight: 550;
}

.eng-node span {
  font-size: 11px;
  color: var(--text-secondary);
}

.eng-flow-arrow {
  color: var(--text-muted);
  flex-shrink: 0;
}

.eng-connected-services {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 25px;
  padding: 10px 0 38px;
  color: var(--text-secondary);
  font-size: 12px;
}

.eng-connected-services span,
.eng-inline {
  display: flex;
  align-items: center;
  gap: 10px;
}

.eng-schema-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 30px 0 22px;
}

.eng-schema-tabs button {
  padding: 9px 16px;
  border-radius: 6px;
  color: var(--text-muted);
  font-size: 12px;
  text-transform: capitalize;
}

.eng-schema-tabs button.active,
.eng-selected {
  background: var(--surface-active);
  color: var(--foreground);
}

.eng-panel-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 15px;
  margin-bottom: 26px;
}

.eng-panel-heading h2 {
  font-size: 16px;
  font-weight: 550;
  text-transform: capitalize;
}

.eng-panel-heading p {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 6px;
}

.eng-input {
  padding: 9px 13px;
  max-width: 100%;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--surface);
  font-size: 12px;
}

.eng-object-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
}

.eng-object {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  min-width: 0;
  gap: 12px;
  padding: 20px;
  border: 1px solid var(--border);
  border-radius: 7px;
}

.eng-object code,
.eng-object strong {
  font-size: 12px;
  overflow-wrap: anywhere;
}

.eng-object span {
  color: var(--text-muted);
  font-size: 10px;
}

.eng-empty {
  padding: 30px;
  color: var(--text-muted);
}

.eng-pipeline-sequence {
  display: flex;
  flex-direction: column;
  gap: 0;
}

.eng-pipeline-sequence > div {
  display: flex;
  align-items: center;
  gap: 18px;
  padding: 17px 0;
  border-bottom: 1px solid var(--border);
}

.eng-pipeline-sequence > div:last-child {
  border-bottom: 0;
}

.eng-stage-number {
  color: var(--text-muted);
  font-family: var(--font-code);
  font-size: 11px;
}

.eng-pipeline-sequence strong {
  font-size: 13px;
  font-weight: 500;
}

.eng-toolbar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  margin: 25px 0 20px;
}

.eng-toolbar label {
  display: flex;
  align-items: center;
  gap: 15px;
  font-size: 12px;
  color: var(--text-secondary);
}

.eng-evidence-row {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  padding: 17px 0;
  border-bottom: 1px solid var(--border);
  font-size: 13px;
}

.eng-evidence-row:last-child {
  border-bottom: 0;
}

.eng-evidence-row span {
  color: var(--text-secondary);
}

.eng-evidence-row strong {
  font-weight: 550;
  font-variant-numeric: tabular-nums;
}

.replay-controls {
  margin-bottom: 28px;
  padding: 30px;
}

.replay-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 25px;
}

.replay-heading h2 {
  font-size: 42px;
  font-weight: 550;
  letter-spacing: -.055em;
}

.replay-heading span,
.replay-endpoints {
  font-size: 12px;
  color: var(--text-muted);
}

.replay-controls input[type="range"] {
  width: 100%;
  accent-color: var(--foreground);
  cursor: pointer;
}

.replay-endpoints {
  display: flex;
  justify-content: space-between;
  margin: 12px 0 25px;
}

.replay-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.documentation-content {
  min-width: 0;
  padding: 16px 30px 40px;
}

.documentation-content h2 {
  font-size: clamp(24px, 3vw, 36px);
  font-weight: 550;
  letter-spacing: -.045em;
  margin-bottom: 18px;
}

.documentation-content > p {
  color: var(--text-secondary);
  font-size: 14px;
  line-height: 1.8;
}

.documentation-items {
  margin: 35px 0;
}

.documentation-items > div {
  border-bottom: 1px solid var(--border);
  padding: 17px 0;
  font-size: 13px;
}

.documentation-source {
  margin-top: 30px;
}

.documentation-source a {
  text-decoration: underline;
  text-underline-offset: 4px;
}

.documentation-pagination {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 15px;
  margin-top: 55px;
  color: var(--text-muted);
  font-size: 12px;
}

@media (max-width: 1250px) {
  .eng-flow {
    flex-wrap: wrap;
  }

  .eng-flow-item {
    flex: 1 1 28%;
  }

  .eng-metrics.four,
  .eng-object-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .eng-metrics {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .eng-flow-item {
    flex: 1 1 100%;
  }

  .eng-flow-arrow {
    display: none;
  }

  .eng-node {
    min-height: 105px;
  }

  .eng-object-grid {
    grid-template-columns: 1fr;
  }

  .documentation-content {
    padding: 15px 4px;
  }

  .replay-controls {
    padding: 20px;
  }

  .replay-heading h2 {
    font-size: 32px;
  }
}
""")

# ==========================================================
# CONNECT ALL ENGINEERING ROUTES
# ==========================================================

workspace_path = SRC / "pages/Workspace.tsx"

workspace = workspace_path.read_text(encoding="utf-8-sig")

imports = """
import Architecture from './workspace/Architecture'
import Pipelines from './workspace/Pipelines'
import DataQuality from './workspace/DataQuality'
import Performance from './workspace/Performance'
import HistoricalReplay from './workspace/HistoricalReplay'
import Documentation from './workspace/Documentation'
import '../styles/engineering.css'
"""

old = ": <ModulePreview />"

new = """: item.path === '/workspace/architecture'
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
                                      : <ModulePreview />"""

if "import Architecture from" not in workspace:

    if old not in workspace:
        raise RuntimeError(
            "Expected module route fallback not found"
        )

    workspace = imports + "\n" + workspace.replace(old, new, 1)

    workspace_path.write_text(workspace, encoding="utf-8")

print("CONNECTED: All six engineering modules")

# ==========================================================
# FINAL EVIDENCE CHECK
# ==========================================================

assert warehouse_tables, "Warehouse inventory is empty"
assert tests, "No dbt test results available"
assert benchmarks, "No benchmark evidence available"

summary = {
    "project": "NexusDW",
    "steps": "276-290",
    "modules": [
        "architecture",
        "pipelines",
        "quality",
        "performance",
        "replay",
        "documentation"
    ],
    "warehouse_objects": len(warehouse_tables),
    "recorded_pipeline_runs": len(pipeline_runs),
    "dbt_tests": len(tests),
    "dbt_tests_passed": sum(
        str(test["status"]).lower() == "pass"
        for test in tests
    ),
    "benchmark_scenarios": len(benchmarks),
    "engineering_exports": 4,
    "live_monitoring": False,
    "historical_replay": "Monthly aggregate progression",
    "browser_runtime_verified": False,
    "backup": str(BACKUP)
}

(ROOT / "reports/web_engineering_summary.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("=" * 80)
print("NEXUSDW ENGINEERING WORKSPACE GENERATED")
print("=" * 80)

for key, value in summary.items():
    print(f"{key}: {value}")

print("=" * 80)
print("Private database credentials: NOT EXPORTED")
print("Raw pipeline errors: NOT EXPORTED")
print("Historical evidence: EXPORTED")
print("Monochrome design: PRESERVED")
print("Landing page: PRESERVED")
print("Business analytics: PRESERVED")
print("SQL workspace: PRESERVED")
print("=" * 80)
