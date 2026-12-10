import { useEffect, useMemo, useState } from 'react'

import {
  Search,
  Download,
  ChevronLeft,
  ChevronRight,
  ArrowUpDown,
} from 'lucide-react'

import type { DataRow } from '../../types/catalog'

import {
  downloadCsv,
  numeric,
  format,
  type Format,
} from '../../lib/analytics'

export interface TableColumn {
  key: string
  label: string
  format?: Format
}

interface Props {
  title: string
  rows: DataRow[]
  columns: TableColumn[]
  filename: string
  note?: string
}

export default function AnalyticsTable({
  title,
  rows,
  columns,
  filename,
  note,
}: Props) {
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(0)
  const [sortKey, setSortKey] = useState('')
  const [descending, setDescending] = useState(true)

  const pageSize = 12

  const filtered = useMemo(() => {
    const term = query.trim().toLowerCase()

    const result = rows.filter(row =>
      columns.some(column =>
        String(row[column.key] ?? '')
          .toLowerCase().includes(term)
      )
    )

    if (sortKey) {
      result.sort((a, b) => {
        const x = a[sortKey]
        const y = b[sortKey]

        const nx = numeric(x)
        const ny = numeric(y)

        const comparison =
          Number.isFinite(nx) && Number.isFinite(ny)
            ? nx - ny
            : String(x ?? '').localeCompare(String(y ?? ''))

        return descending ? -comparison : comparison
      })
    }

    return result
  }, [rows, columns, query, sortKey, descending])

  const pages = Math.max(
    1, Math.ceil(filtered.length / pageSize)
  )

  const safePage = Math.min(page, pages - 1)

  useEffect(() => {
    setPage(0)
  }, [query, sortKey, descending])

  const visible = filtered.slice(
    safePage * pageSize,
    (safePage + 1) * pageSize,
  )

  return (
    <section className="bi-table-panel">
      <header className="bi-table-header">
        <div>
          <h2>{title}</h2>

          {note && <p>{note}</p>}
        </div>

        <div className="bi-table-actions">
          <label className="bi-table-search">
            <Search size={15} />

            <input
              value={query}
              onChange={event =>
                setQuery(event.target.value)
              }
              placeholder="Search records..."
              aria-label={'Search ' + title}
            />
          </label>

          <button
            className="bi-control"
            onClick={() => downloadCsv(
              filtered,
              columns.map(column => column.key),
              filename,
            )}
            disabled={!filtered.length}
          >
            <Download size={15} /> CSV
          </button>
        </div>
      </header>

      <div className="bi-table-scroll">
        <table>
          <thead>
            <tr>
              {columns.map(column => (
                <th key={column.key}>
                  <button
                    onClick={() => {
                      if (sortKey === column.key) {
                        setDescending(value => !value)
                      } else {
                        setSortKey(column.key)
                        setDescending(true)
                      }
                    }}
                  >
                    {column.label}
                    <ArrowUpDown size={11} />
                  </button>
                </th>
              ))}
            </tr>
          </thead>

          <tbody>
            {visible.map((row, index) => (
              <tr key={index}>
                {columns.map(column => (
                  <td key={column.key}>
                    {column.format
                      ? format(
                          numeric(row[column.key]),
                          column.format,
                        )
                      : String(row[column.key] ?? '—')}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>

        {!visible.length && (
          <div className="bi-chart-empty">
            No matching records.
          </div>
        )}
      </div>

      <footer className="bi-table-footer">
        <span>
          {filtered.length
            ? safePage * pageSize + 1
            : 0}
          {' – '}
          {Math.min(
            (safePage + 1) * pageSize,
            filtered.length,
          )}
          {' of '}
          {filtered.length.toLocaleString('en-GB')}
        </span>

        <div>
          <button
            className="bi-control"
            disabled={safePage === 0}
            onClick={() => setPage(safePage - 1)}
            aria-label="Previous page"
          >
            <ChevronLeft size={16} />
          </button>

          <span>{safePage + 1} / {pages}</span>

          <button
            className="bi-control"
            disabled={safePage >= pages - 1}
            onClick={() => setPage(safePage + 1)}
            aria-label="Next page"
          >
            <ChevronRight size={16} />
          </button>
        </div>
      </footer>
    </section>
  )
}
