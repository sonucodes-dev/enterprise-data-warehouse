import { useEffect, useState } from 'react'

import {
  Database,
  LayoutDashboard,
  ShieldCheck,
  FileCheck,
  Layers3,
  CircleAlert,
  LoaderCircle,
  ArrowUpRight,
} from 'lucide-react'

import {
  loadCatalog,
  loadDataset,
  formatNumber,
  formatCurrency,
} from '../lib/data'

import type {
  Catalog,
  DataRow,
} from '../types/catalog'

export default function App() {
  const [catalog, setCatalog] =
    useState<Catalog | null>(null)

  const [kpis, setKpis] =
    useState<DataRow[]>([])

  const [error, setError] =
    useState('')

  useEffect(() => {
    let cancelled = false

    async function initialize() {
      try {
        const result = await loadCatalog()

        const metrics = await loadDataset(
          result,
          'mart_executive_kpis'
        )

        if (!cancelled) {
          setCatalog(result)
          setKpis(metrics)
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : String(err)
          )
        }
      }
    }

    void initialize()

    return () => {
      cancelled = true
    }
  }, [])

  function getMetric(name: string): number {
    const row = kpis.find(
      item => item.metric_name === name
    )

    return Number(row?.metric_value ?? NaN)
  }

  const metrics = [
    {
      label: 'Gross merchandise sales',
      value: getMetric('retail_gross_sales'),
      currency: true,
      origin: 'Historical retail',
    },
    {
      label: 'Sales orders',
      value: getMetric('retail_sales_orders'),
      currency: false,
      origin: 'Historical retail',
    },
    {
      label: 'Closing inventory',
      value: getMetric('inventory_closing_units'),
      currency: false,
      origin: 'Simulated operations',
    },
    {
      label: 'Completed shipments',
      value: getMetric('logistics_completed_shipments'),
      currency: false,
      origin: 'Simulated operations',
    },
  ]

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center
                        justify-between px-6 py-5">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-blue-600 p-3 text-white">
              <Database size={23} />
            </div>

            <div>
              <h1 className="text-xl font-bold tracking-tight">
                NexusDW
              </h1>

              <p className="text-xs text-slate-500">
                Enterprise Intelligence Platform
              </p>
            </div>
          </div>

          <span className="hidden rounded-full bg-blue-50
                           px-3 py-1.5 text-xs font-medium
                           text-blue-700 sm:block">
            Development preview
          </span>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-10">
        <div className="mb-8">
          <div className="mb-3 flex items-center gap-2
                          text-sm text-slate-500">
            <LayoutDashboard size={16} />
            Workspace / Overview
          </div>

          <h2 className="text-3xl font-bold tracking-tight">
            Enterprise overview
          </h2>

          <p className="mt-2 text-slate-500">
            Historical retail and simulated operational analytics
          </p>
        </div>

        {error && (
          <div role="alert"
               className="mb-6 flex items-center gap-3
                          rounded-xl border border-red-200
                          bg-red-50 p-4 text-red-700">
            <CircleAlert size={20} />
            {error}
          </div>
        )}

        {!catalog && !error && (
          <div className="flex items-center gap-3
                          rounded-xl border border-slate-200
                          bg-white p-6 text-slate-500">
            <LoaderCircle
              className="animate-spin"
              size={20}
            />
            Loading analytical data...
          </div>
        )}

        {catalog && (
          <>
            <section className="mb-6 grid gap-4
                                sm:grid-cols-2
                                lg:grid-cols-4">
              {metrics.map(metric => (
                <article
                  key={metric.label}
                  className="rounded-xl border border-slate-200
                             bg-white p-5 shadow-sm"
                >
                  <div className="flex items-center justify-between
                                  gap-2 text-sm text-slate-500">
                    {metric.label}
                    <ArrowUpRight
                      size={16}
                      className="shrink-0 text-slate-400"
                    />
                  </div>

                  <div className="mt-4 text-3xl
                                  font-semibold tracking-tight">
                    {!Number.isFinite(metric.value)
                      ? 'Unavailable'
                      : metric.currency
                        ? formatCurrency(metric.value)
                        : formatNumber(metric.value)}
                  </div>

                  <p className="mt-3 text-xs text-slate-500">
                    {metric.origin}
                  </p>
                </article>
              ))}
            </section>

            <section className="grid gap-4 md:grid-cols-3">
              <article className="rounded-xl border
                                  border-slate-200 bg-white p-6">
                <Layers3 className="mb-4 text-blue-600" />
                <p className="text-sm text-slate-500">
                  Published datasets
                </p>
                <div className="mt-2 text-3xl font-semibold">
                  {catalog.dataset_count}
                </div>
              </article>

              <article className="rounded-xl border
                                  border-slate-200 bg-white p-6">
                <FileCheck className="mb-4 text-teal-600" />
                <p className="text-sm text-slate-500">
                  Analytical formats
                </p>
                <div className="mt-2 text-xl font-semibold">
                  Parquet + JSON
                </div>
              </article>

              <article className="rounded-xl border
                                  border-slate-200 bg-white p-6">
                <ShieldCheck className="mb-4 text-emerald-600" />
                <p className="text-sm text-slate-500">
                  Reporting currency
                </p>
                <div className="mt-2 text-3xl font-semibold">
                  {catalog.currency}
                </div>
              </article>
            </section>

            <section className="mt-6 rounded-xl border
                                border-slate-200 bg-white p-6">
              <h3 className="text-lg font-semibold">
                Data catalog
              </h3>

              <p className="mt-1 text-sm text-slate-500">
                Available analytical datasets
              </p>

              <div className="mt-5 overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-200
                                    bg-slate-50 text-slate-500">
                    <tr>
                      <th className="p-3">Dataset</th>
                      <th className="p-3 text-right">Rows</th>
                      <th className="p-3 text-right">Parquet size</th>
                    </tr>
                  </thead>
                  <tbody>
                    {catalog.datasets.map(item => (
                      <tr key={item.name}
                          className="border-b border-slate-100
                                     hover:bg-slate-50">
                        <td className="p-3 font-medium">
                          {item.name}
                        </td>
                        <td className="p-3 text-right">
                          {formatNumber(item.records)}
                        </td>
                        <td className="p-3 text-right">
                          {(item.parquet.size_bytes / 1024)
                            .toFixed(2)} KB
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            <div className="mt-6 rounded-xl
                            border border-amber-200
                            bg-amber-50 p-4
                            text-sm text-amber-900">
              {catalog.publication_notice}
            </div>
          </>
        )}
      </main>

      <footer className="border-t border-slate-200
                         bg-white px-6 py-6
                         text-center text-xs text-slate-500">
        NexusDW - Enterprise Data Warehouse
      </footer>
    </div>
  )
}
