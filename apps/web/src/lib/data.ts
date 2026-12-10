import type {
  Catalog,
  DataRow,
} from '../types/catalog'

function publicUrl(path: string): string {
  return import.meta.env.BASE_URL
    + path.replace(/^\/+/, '')
}

export async function loadCatalog(): Promise<Catalog> {
  const response = await fetch(
    publicUrl('data/catalog.json')
  )

  if (!response.ok) {
    throw new Error(
      `Catalog request failed: ${response.status}`
    )
  }

  const catalog = await response.json() as Catalog

  if (!Array.isArray(catalog.datasets)) {
    throw new Error('Invalid analytical catalog')
  }

  return catalog
}

export async function loadDataset(
  catalog: Catalog,
  name: string,
): Promise<DataRow[]> {
  const dataset = catalog.datasets.find(
    item => item.name === name
  )

  if (!dataset) {
    throw new Error(`Unknown dataset: ${name}`)
  }

  const response = await fetch(
    publicUrl(dataset.json.url)
  )

  if (!response.ok) {
    throw new Error(
      `Dataset request failed: ${response.status}`
    )
  }

  const rows = await response.json()

  if (!Array.isArray(rows)) {
    throw new Error(`Invalid dataset format: ${name}`)
  }

  return rows as DataRow[]
}

export function formatNumber(
  value: number,
): string {
  return new Intl.NumberFormat('en-GB')
    .format(value)
}

export function formatCurrency(
  value: number,
): string {
  return new Intl.NumberFormat('en-GB', {
    style: 'currency',
    currency: 'GBP',
    notation: 'compact',
    maximumFractionDigits: 2,
  }).format(value)
}
