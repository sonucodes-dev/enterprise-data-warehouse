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
