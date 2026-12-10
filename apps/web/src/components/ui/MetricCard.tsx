import Card from './Card'

export type MetricCondition =
  | 'neutral'
  | 'positive'
  | 'negative'
  | 'warning'

interface MetricCardProps {
  label: string
  value: string
  condition?: MetricCondition
  detail?: string
}

export default function MetricCard({
  label,
  value,
  condition = 'neutral',
  detail,
}: MetricCardProps) {
  return (
    <Card className="metric-card">
      <span className="metric-label">
        {label}
      </span>

      <strong
        className={
          `metric-value metric-value--${condition}`
        }
      >
        {value}
      </strong>

      {detail && (
        <span className="metric-detail">
          {detail}
        </span>
      )}
    </Card>
  )
}
