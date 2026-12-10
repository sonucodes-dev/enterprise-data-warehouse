import { useEffect, useState } from 'react'
import { loadCatalog, loadDataset } from '../lib/data'
import type { Catalog, DataRow } from '../types/catalog'

export function useWarehouseData() {
  const [catalog, setCatalog] = useState<Catalog | null>(null)
  const [kpis, setKpis] = useState<DataRow[]>([])
  const [sales, setSales] = useState<DataRow[]>([])
  const [logistics, setLogistics] = useState<DataRow[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true

    async function load() {
      try {
        const c = await loadCatalog()

        const [k, s, l] = await Promise.all([
          loadDataset(c, 'mart_executive_kpis'),
          loadDataset(c, 'mart_sales_monthly'),
          loadDataset(c, 'mart_logistics_monthly'),
        ])

        if (active) {
          setCatalog(c)
          setKpis(k)
          setSales(s)
          setLogistics(l)
        }
      } catch (e) {
        if (active) {
          setError(e instanceof Error ? e.message : String(e))
        }
      }
    }

    void load()

    return () => { active = false }
  }, [])

  function metric(name: string) {
    const row = kpis.find(r => r.metric_name === name)
    return Number(row?.metric_value ?? NaN)
  }

  return {
    catalog,
    kpis,
    sales,
    logistics,
    metric,
    error,
    loading: !catalog && !error,
  }
}
