import { useEffect, useState } from 'react'
import { loadCatalog } from '../lib/data'
import type { Catalog } from '../types/catalog'

export function useCatalog() {
  const [catalog, setCatalog] =
    useState<Catalog | null>(null)

  const [error, setError] = useState('')

  useEffect(() => {
    let active = true

    loadCatalog()
      .then(result => {
        if (active) setCatalog(result)
      })
      .catch(error => {
        if (active) {
          setError(
            error instanceof Error
              ? error.message
              : String(error)
          )
        }
      })

    return () => {
      active = false
    }
  }, [])

  return {
    catalog,
    error,
    loading: !catalog && !error,
  }
}
