import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts'

import type { DataRow } from '../../types/catalog'

import {
  format,
  numeric,
  type Format,
} from '../../lib/analytics'

export interface Series {
  field: string
  label: string
  color: string
}

interface Props {
  rows: DataRow[]
  category: string
  series: Series[]
  kind?: 'line' | 'bar' | 'horizontal' | 'donut'
  valueFormat?: Format
  categoryColors?: Record<string, string>
}

export default function BusinessChart({
  rows,
  category,
  series,
  kind = 'line',
  valueFormat = 'number',
  categoryColors = {},
}: Props) {
  const data = rows.map(row => ({
    category: String(row[category] ?? 'Unknown'),
    ...Object.fromEntries(
      series.map(item => [
        item.field,
        Number.isFinite(numeric(row[item.field]))
          ? numeric(row[item.field])
          : null,
      ])
    ),
  }))

  const valid = data.some(row =>
    series.some(item =>
      typeof row[item.field as keyof typeof row] === 'number'
    )
  )

  if (!data.length || !valid) {
    return (
      <div className="bi-chart-empty">
        No data available for this selection.
      </div>
    )
  }

  const horizontal = kind === 'horizontal'

  const tick = {
    fontSize: 11,
    fill: 'var(--text-muted)',
  }

  const tooltipStyle = {
    background: 'var(--surface)',
    border: '1px solid var(--border)',
    borderRadius: 8,
    color: 'var(--foreground)',
  }

  const tooltip = (
    <Tooltip
      formatter={value =>
        format(Number(value), valueFormat)
      }
      contentStyle={tooltipStyle}
      labelStyle={{ color: 'var(--foreground)' }}
      itemStyle={{ color: 'var(--foreground)' }}
    />
  )

  const legend = (
    <div className="workspace-chart-legend">
      {series.map(item => (
        <span key={item.field}>
          <i style={{ background: item.color }} />
          {item.label}
        </span>
      ))}
    </div>
  )

  if (kind === 'donut') {
    const field = series[0].field

    const pieData = rows
      .map(row => ({
        name: String(row[category]),
        value: numeric(row[field]),
      }))
      .filter(row =>
        Number.isFinite(row.value) && row.value >= 0
      )

    const total = pieData.reduce(
      (result, row) => result + row.value, 0
    )

    if (!total) {
      return (
        <div className="bi-chart-empty">
          No positive values to display.
        </div>
      )
    }

    const palette = [
      'var(--chart-primary)',
      'var(--chart-secondary)',
      'var(--chart-tertiary)',
      'var(--chart-warning)',
      'var(--chart-negative)',
      'var(--chart-neutral)',
    ]

    return (
      <>
        <div className="workspace-chart bi-donut">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={pieData}
                dataKey="value"
                nameKey="name"
                innerRadius="65%"
                outerRadius="88%"
                stroke="none"
                isAnimationActive={false}
              >
                {pieData.map((row, index) => (
                  <Cell
                    key={row.name}
                    fill={
                      categoryColors[row.name]
                      ?? palette[index % palette.length]
                    }
                  />
                ))}
              </Pie>

              {tooltip}
            </PieChart>
          </ResponsiveContainer>

          <div className="bi-donut-center">
            <strong>
              {format(total, valueFormat, true)}
            </strong>
            <small>Total</small>
          </div>
        </div>

        <div className="bi-donut-legend">
          {pieData.map((row, index) => (
            <div key={row.name}>
              <i style={{
                background:
                  categoryColors[row.name]
                  ?? palette[index % palette.length],
              }} />

              <span>
                {row.name.replaceAll('_', ' ')}
              </span>

              <strong>
                {(row.value / total * 100).toFixed(1)}%
              </strong>
            </div>
          ))}
        </div>
      </>
    )
  }

  return (
    <>
      {legend}

      <div className="workspace-chart bi-chart">
        <ResponsiveContainer width="100%" height="100%">
          {kind === 'line' ? (
            <LineChart
              data={data}
              margin={{ top: 8, right: 12, bottom: 5, left: 0 }}
            >
              <CartesianGrid
                vertical={false}
                stroke="var(--chart-grid)"
                strokeDasharray="3 5"
              />

              <XAxis
                dataKey="category"
                tick={tick}
                axisLine={false}
                tickLine={false}
                minTickGap={28}
              />

              <YAxis
                tick={tick}
                axisLine={false}
                tickLine={false}
                width={72}
                tickFormatter={value =>
                  format(value, valueFormat, true)
                }
              />

              {tooltip}

              {series.map(item => (
                <Line
                  key={item.field}
                  type="linear"
                  dataKey={item.field}
                  name={item.label}
                  stroke={item.color}
                  strokeWidth={2.2}
                  dot={false}
                  connectNulls={false}
                  isAnimationActive={false}
                />
              ))}
            </LineChart>
          ) : (
            <BarChart
              data={data}
              layout={horizontal ? 'vertical' : 'horizontal'}
              margin={{ top: 8, right: 12, bottom: 5, left: 0 }}
            >
              <CartesianGrid
                horizontal={!horizontal}
                vertical={horizontal}
                stroke="var(--chart-grid)"
                strokeDasharray="3 5"
              />

              {horizontal ? (
                <>
                  <XAxis
                    type="number"
                    tick={tick}
                    axisLine={false}
                    tickLine={false}
                    tickFormatter={value =>
                      format(value, valueFormat, true)
                    }
                  />

                  <YAxis
                    type="category"
                    dataKey="category"
                    width={105}
                    tick={tick}
                    axisLine={false}
                    tickLine={false}
                  />
                </>
              ) : (
                <>
                  <XAxis
                    dataKey="category"
                    tick={tick}
                    axisLine={false}
                    tickLine={false}
                    minTickGap={25}
                  />

                  <YAxis
                    tick={tick}
                    axisLine={false}
                    tickLine={false}
                    width={72}
                    tickFormatter={value =>
                      format(value, valueFormat, true)
                    }
                  />
                </>
              )}

              {tooltip}

              {series.map(item => (
                <Bar
                  key={item.field}
                  dataKey={item.field}
                  name={item.label}
                  fill={item.color}
                  radius={3}
                  maxBarSize={42}
                  isAnimationActive={false}
                >
                  {data.map((row, index) => (
                    <Cell
                      key={index}
                      fill={
                        categoryColors[row.category]
                        ?? item.color
                      }
                    />
                  ))}
                </Bar>
              ))}
            </BarChart>
          )}
        </ResponsiveContainer>
      </div>
    </>
  )
}
