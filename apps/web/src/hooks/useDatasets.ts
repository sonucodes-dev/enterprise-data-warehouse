import { useEffect, useState } from 'react'
import { loadCatalog, loadDataset } from '../lib/data'
import type { Catalog, DataRow } from '../types/catalog'

const cache = new Map<string, Promise<DataRow[]>>()

let catalogPromise: Promise<Catalog> | undefined

function getCatalog() {
  if (!catalogPromise) {
    catalogPromise = loadCatalog().catch(error => {
      catalogPromise = undefined
      throw error
    })
  }

  return catalogPromise
}

async function getDataset(
  catalog: Catalog,
  name: string,
) {
  let pending = cache.get(name)

  if (!pending) {
    pending = loadDataset(catalog, name).catch(error => {
      cache.delete(name)
      throw error
    })

    cache.set(name, pending)
  }

  return pending
}

export function useDatasets(names: string[]) {
  const key = JSON.stringify(names)

  const [data, setData] = useState<
    Record<string, DataRow[]>
  >({})

  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true

    setLoading(true)
    setError('')
    setData({})

    async function initialize() {
      try {
        const catalog = await getCatalog()

        const entries = await Promise.all(
          (JSON.parse(key) as string[]).map(
            async name => [
              name,
              await getDataset(catalog, name),
            ] as const
          )
        )

        if (active) {
          setData(Object.fromEntries(entries))
          setLoading(false)
        }
      } catch (e) {
        if (active) {
          setError(
            e instanceof Error ? e.message : String(e)
          )
          setLoading(false)
        }
      }
    }

    void initialize()

    return () => {
      active = false
    }
  }, [key, attempt])

  return {
    data,
    loading,
    error,
    retry: () => setAttempt(value => value + 1),
    rows: (name: string) => data[name] ?? [],
  }
}
