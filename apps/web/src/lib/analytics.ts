import type { DataRow } from '../types/catalog'

export type Format =
  | 'number'
  | 'currency'
  | 'percent'
  | 'decimal'

export function numeric(value: unknown): number {
  if (value === null || value === undefined || value === '') {
    return NaN
  }

  const number = Number(value)

  return Number.isFinite(number) ? number : NaN
}

export function sum(rows: DataRow[], field: string) {
  const values = rows
    .map(row => numeric(row[field]))
    .filter(Number.isFinite)

  return values.length
    ? values.reduce((a, b) => a + b, 0)
    : NaN
}

export function ratio(
  numerator: number,
  denominator: number,
) {
  return Number.isFinite(numerator)
    && Number.isFinite(denominator)
    && denominator !== 0
      ? numerator / denominator * 100
      : NaN
}

export function format(
  value: number,
  kind: Format = 'number',
  compact = false,
): string {
  if (!Number.isFinite(value)) return '—'

  if (kind === 'percent') {
    return new Intl.NumberFormat('en-GB', {
      maximumFractionDigits: 2,
    }).format(value) + '%'
  }

  return new Intl.NumberFormat('en-GB', {
    ...(kind === 'currency'
      ? { style: 'currency', currency: 'GBP' }
      : {}),
    notation: compact ? 'compact' : 'standard',
    maximumFractionDigits:
      kind === 'number' && !compact ? 0 : 2,
  }).format(value)
}

export function monthFilter(
  rows: DataRow[],
  start: string,
  end: string,
) {
  return rows.filter(row => {
    const month = String(row.year_month)

    return (!start || month >= start)
      && (!end || month <= end)
  })
}

export function uniqueValues(
  rows: DataRow[],
  column: string,
) {
  return [...new Set(
    rows
      .map(row => String(row[column] ?? ''))
      .filter(Boolean)
  )].sort()
}

export function ranked(
  rows: DataRow[],
  field: string,
  limit = 10,
) {
  return [...rows]
    .filter(row => Number.isFinite(numeric(row[field])))
    .sort((a, b) =>
      numeric(b[field]) - numeric(a[field])
    )
    .slice(0, limit)
}

export function aggregateBy(
  rows: DataRow[],
  dimension: string,
  fields: string[],
): DataRow[] {
  const groups = new Map<string, DataRow[]>()

  for (const row of rows) {
    const key = String(row[dimension] ?? 'Unknown')
    const list = groups.get(key) ?? []

    list.push(row)
    groups.set(key, list)
  }

  return [...groups.entries()].map(([key, values]) => ({
    [dimension]: key,
    ...Object.fromEntries(
      fields.map(field => [
        field,
        Number.isFinite(sum(values, field))
          ? sum(values, field)
          : null,
      ])
    ),
  }))
}

export function downloadCsv(
  rows: DataRow[],
  columns: string[],
  filename: string,
) {
  function cell(value: unknown) {
    let raw = String(value ?? '')

    // Prevent spreadsheet formula injection.
    if (
      typeof value === 'string'
      && /^[=+\-@\t\r]/.test(raw)
    ) {
      if (!/^-?\d+(\.\d+)?$/.test(raw)) {
        raw = "'" + raw
      }
    }

    return '"' + raw.replace(/"/g, '""') + '"'
  }

  const csv = [
    columns.map(cell).join(','),
    ...rows.map(row =>
      columns.map(column => cell(row[column])).join(',')
    ),
  ].join('\r\n')

  const blob = new Blob(
    ['\uFEFF', csv],
    { type: 'text/csv;charset=utf-8' }
  )

  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')

  anchor.href = url
  anchor.download = filename
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()

  window.setTimeout(
    () => URL.revokeObjectURL(url),
    1000,
  )
}
