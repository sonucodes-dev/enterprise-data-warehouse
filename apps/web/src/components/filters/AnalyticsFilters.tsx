import { RotateCcw } from 'lucide-react'

interface Props {
  months: string[]
  start: string
  end: string
  setStart: (value: string) => void
  setEnd: (value: string) => void
}

export default function AnalyticsFilters({
  months,
  start,
  end,
  setStart,
  setEnd,
}: Props) {
  return (
    <div className="bi-filters">
      <div className="bi-filter-label">
        Reporting period
      </div>

      <label>
        <span>From</span>

        <select
          value={start}
          onChange={event => {
            const next = event.target.value
            setStart(next)

            if (end && next > end) {
              setEnd(next)
            }
          }}
        >
          <option value="">All months</option>

          {months.map(month => (
            <option key={month}>{month}</option>
          ))}
        </select>
      </label>

      <label>
        <span>To</span>

        <select
          value={end}
          onChange={event => {
            const next = event.target.value
            setEnd(next)

            if (start && next && next < start) {
              setStart(next)
            }
          }}
        >
          <option value="">All months</option>

          {months.map(month => (
            <option key={month}>{month}</option>
          ))}
        </select>
      </label>

      <button
        className="bi-control"
        onClick={() => {
          setStart('')
          setEnd('')
        }}
      >
        <RotateCcw size={14} />
        Reset
      </button>
    </div>
  )
}
