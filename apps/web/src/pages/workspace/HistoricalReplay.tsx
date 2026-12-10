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
