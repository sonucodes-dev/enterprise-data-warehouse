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
