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
            Physical SQL types can be inspected using
            SELECT queries against information_schema.columns.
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
