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
