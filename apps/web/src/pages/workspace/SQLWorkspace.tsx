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
