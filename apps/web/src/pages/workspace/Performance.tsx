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
