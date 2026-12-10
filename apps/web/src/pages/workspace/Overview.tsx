import { Link } from 'react-router-dom'

import {
  ArrowUpRight,
  Database,
  ShieldCheck,
  Layers,
  Clock,
} from 'lucide-react'

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell,
} from 'recharts'

import PageHeader from '../../components/ui/PageHeader'
import MetricCard from '../../components/ui/MetricCard'
import ChartPanel from '../../components/ui/ChartPanel'
import DataState from '../../components/ui/DataState'

import { useWarehouseData } from '../../hooks/useWarehouseData'

import {
  SalesChart,
  DeliveryChart,
  money,
  number,
} from '../../components/landing/Illustrations'

export default function Overview() {
  const data = useWarehouseData()

  const deliveryRate = data.metric(
    'logistics_on_time_rate'
  )

  const metrics = [
    {
      label: 'Gross sales',
      value: money(data.metric('retail_gross_sales')),
      detail: 'Historical retail',
    },
    {
      label: 'Sales orders',
      value: number(data.metric('retail_sales_orders')),
      detail: 'Historical retail',
    },
    {
      label: 'Closing inventory',
      value: number(
        data.metric('inventory_closing_units')
      ),
      detail: 'Simulated operations',
    },
    {
      label: 'Completed shipments',
      value: number(
        data.metric('logistics_completed_shipments')
      ),
      detail: 'Simulated operations',
    },
    {
      label: 'On-time delivery',
      value: Number.isFinite(deliveryRate)
        ? deliveryRate.toFixed(2) + '%'
        : '—',
      detail: 'Simulated operations',
    },
    {
      label: 'Purchase orders',
      value: number(
        data.metric('procurement_purchase_orders')
      ),
      detail: 'Simulated operations',
    },
  ]

  const monthlyShipments = [...data.logistics]
    .sort((a, b) =>
      String(a.year_month).localeCompare(
        String(b.year_month)
      )
    )
    .map(row => ({
      month: String(row.year_month),
      onTime: Number(row.on_time_shipments),
      late: Number(row.late_shipments),
    }))

  const operatingValues = [
    {
      name: 'Ordered value',
      value: data.metric('procurement_ordered_value'),
      color: 'var(--chart-primary)',
    },
    {
      name: 'Outstanding value',
      value: data.metric(
        'procurement_outstanding_value'
      ),
      color: 'var(--chart-warning)',
    },
  ].filter(item => Number.isFinite(item.value))

  const modules = [
    ['Sales', 'Commercial performance', 'sales'],
    ['Inventory', 'Warehouse and stock', 'inventory'],
    ['Logistics', 'Delivery performance', 'logistics'],
    ['Finance', 'Simulated ledger', 'finance'],
    ['Procurement', 'Supplier operations', 'procurement'],
  ]

  return (
    <div className="workspace-page animate-appear">
      <PageHeader
        title="Overview"
        subtitle="Enterprise performance at a glance."
        actions={
          <span className="workspace-date-label">
            <Clock size={14} />
            Dec 2009 – Dec 2011
          </span>
        }
      />

      <DataState
        loading={data.loading}
        error={data.error}
      />

      <div className="executive-metrics">
        {metrics.map(metric => (
          <MetricCard
            key={metric.label}
            {...metric}
          />
        ))}
      </div>

      <div className="executive-chart-grid">

        <ChartPanel
          title="Sales performance"
          subtitle="Gross sales and net merchandise sales"
          className="wide-panel"
        >
          <div className="workspace-chart-legend">
            <span>
              <i style={{
                background: 'var(--chart-primary)'
              }} />
              Gross sales
            </span>

            <span>
              <i style={{
                background: 'var(--chart-secondary)'
              }} />
              Net merchandise sales
            </span>
          </div>

          <SalesChart rows={data.sales} />

          <p className="chart-note">
            December 2011 is a partial month.
          </p>
        </ChartPanel>

        <ChartPanel
          title="Delivery performance"
          subtitle="Completed shipments"
        >
          <DeliveryChart rows={data.logistics} />
        </ChartPanel>

        <ChartPanel
          title="Shipment activity"
          subtitle="Monthly delivery outcomes"
          className="wide-panel"
        >
          <div className="workspace-chart-legend">
            <span>
              <i style={{
                background: 'var(--chart-positive)'
              }} />
              On time
            </span>
            <span>
              <i style={{
                background: 'var(--chart-negative)'
              }} />
              Late
            </span>
          </div>

          <div className="workspace-chart">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={monthlyShipments}>
                <CartesianGrid
                  vertical={false}
                  stroke="var(--chart-grid)"
                  strokeDasharray="3 5"
                />

                <XAxis
                  dataKey="month"
                  tick={{
                    fill: 'var(--text-muted)',
                    fontSize: 10,
                  }}
                  axisLine={false}
                  tickLine={false}
                />

                <YAxis
                  tick={{
                    fill: 'var(--text-muted)',
                    fontSize: 10,
                  }}
                  axisLine={false}
                  tickLine={false}
                />

                <Tooltip
                  contentStyle={{
                    background: 'var(--surface)',
                    border: '1px solid var(--border)',
                    color: 'var(--foreground)',
                  }}
                />

                <Bar
                  name="On time"
                  dataKey="onTime"
                  stackId="shipments"
                  fill="var(--chart-positive)"
                />

                <Bar
                  name="Late"
                  dataKey="late"
                  stackId="shipments"
                  fill="var(--chart-negative)"
                  radius={[3, 3, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartPanel>

        <ChartPanel
          title="Procurement value"
          subtitle="Full-period simulated operations"
        >
          <div className="workspace-chart">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={operatingValues}
                layout="vertical"
              >
                <XAxis type="number" hide />

                <YAxis
                  type="category"
                  dataKey="name"
                  width={110}
                  tick={{
                    fill: 'var(--text-secondary)',
                    fontSize: 11,
                  }}
                  axisLine={false}
                  tickLine={false}
                />

                <Tooltip
                  formatter={value => money(Number(value))}
                  contentStyle={{
                    background: 'var(--surface)',
                    border: '1px solid var(--border)',
                    color: 'var(--foreground)',
                  }}
                />

                <Bar dataKey="value" radius={4}>
                  {operatingValues.map(item => (
                    <Cell
                      key={item.name}
                      fill={item.color}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="procurement-values">
            {operatingValues.map(item => (
              <div key={item.name}>
                <span>{item.name}</span>
                <strong>{money(item.value)}</strong>
              </div>
            ))}
          </div>
        </ChartPanel>

      </div>

      <section className="workspace-section">
        <h2>Business analytics</h2>

        <div className="business-module-list">
          {modules.map(([title, detail, path]) => (
            <Link
              key={path}
              to={'/workspace/' + path}
              className="business-module"
            >
              <div>
                <strong>{title}</strong>
                <span>{detail}</span>
              </div>

              <ArrowUpRight size={17} />
            </Link>
          ))}
        </div>
      </section>

      <section className="workspace-section">
        <h2>Warehouse evidence</h2>

        <div className="engineering-summary">
          {[
            [
              Database,
              'Public datasets',
              String(data.catalog?.dataset_count ?? '—'),
              '/workspace/explorer',
            ],
            [
              Layers,
              'Analytics marts',
              '16',
              '/workspace/architecture',
            ],
            [
              ShieldCheck,
              'Recorded dbt tests',
              '186/186',
              '/workspace/quality',
            ],
          ].map(([Icon, label, value, path]) => {
            const EvidenceIcon = Icon as typeof Database

            return (
              <Link
                key={String(label)}
                to={String(path)}
                className="evidence-item"
              >
                <EvidenceIcon size={19} />
                <span>{String(label)}</span>
                <strong>{String(value)}</strong>
              </Link>
            )
          })}
        </div>
      </section>

      <footer className="workspace-disclosure">
        Historical retail data and simulated operational records.
        Engineering statistics reflect recorded local executions.
      </footer>
    </div>
  )
}
