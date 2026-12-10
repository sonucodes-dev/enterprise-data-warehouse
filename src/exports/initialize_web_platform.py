from pathlib import Path
from datetime import datetime
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "apps/web"
DATA = WEB / "public/data"

def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")

def write_json(path, data):
    write(path, json.dumps(data, indent=2, ensure_ascii=False))

print("=" * 75)
print("NEXUSDW FRONTEND FOUNDATION")
print("=" * 75)

# ==================================================
# 1. SAFE PUBLIC DATA PREPARATION
# ==================================================

catalog_path = DATA / "catalog.json"

catalog = json.loads(
    catalog_path.read_text(encoding="utf-8-sig")
)

backup = (
    ROOT / "data/processed/web_data_backups"
    / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
)

shutil.copytree(DATA, backup)

print(f"Public data backup: {backup}")

# Publish only explicitly approved datasets.

approved_marts = {
    "mart_sales_daily",
    "mart_sales_monthly",
    "mart_sales_product",
    "mart_sales_country",
    "mart_inventory_stock",
    "mart_inventory_warehouse",
    "mart_inventory_monthly",
    "mart_logistics_monthly",
    "mart_logistics_carrier",
    "mart_logistics_country",
    "mart_finance_monthly",
    "mart_finance_department",
    "mart_procurement_monthly",
    "mart_procurement_supplier",
    "mart_procurement_status",
    "mart_executive_kpis"
}

approved_analytics = {
    "01_monthly_sales_growth",
    "02_running_sales_total",
    "03_product_pareto_analysis",
    "05_customer_cohort_retention",
    "06_country_sales_contribution",
    "07_inventory_abc_analysis",
    "08_inventory_stock_alerts",
    "09_carrier_performance_ranking",
    "10_supplier_performance_ranking",
    "11_finance_expense_contribution",
    "12_shipment_delivery_percentiles"
}

approved = approved_marts | {
    "analytics_" + name
    for name in approved_analytics
}

sensitive_columns = {
    "customer_id",
    "customer_key",
    "invoice_no",
    "invoice_number",
    "source_raw_id",
    "source_raw_ids",
    "email",
    "phone",
    "address"
}

published = []
excluded = []
approved_files = set()

for item in catalog["datasets"]:

    name = item["name"]

    columns = {
        column.lower()
        for column in item.get("columns", [])
        if isinstance(column, str)
    }

    if (
        name not in approved
        or columns.intersection(sensitive_columns)
    ):

        excluded.append(name)
        print(f"EXCLUDED: {name}")
        continue

    valid = True
    paths = []

    for fmt in ["json", "parquet"]:

        relative = item[fmt]["url"].lstrip("/")
        path = (WEB / "public" / relative).resolve()

        if not path.is_relative_to(DATA.resolve()):
            raise RuntimeError("Unsafe catalog path")

        if not path.is_file():
            raise FileNotFoundError(path)

        expected_hash = item[fmt].get("sha256")

        actual_hash = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()

        if expected_hash and expected_hash != actual_hash:
            raise RuntimeError(
                f"Checksum mismatch: {name}/{fmt}"
            )

        paths.append(path)

    if valid:

        published.append(item)
        approved_files.update(paths)

assert published, "No approved datasets"

# Remove non-approved exports from the public directory.
# Original warehouse exports remain untouched.

for folder, extension in [
    ("json", "*.json"),
    ("parquet", "*.parquet")
]:

    for path in (DATA / folder).glob(extension):

        if path.resolve() not in approved_files:
            path.unlink()

catalog["datasets"] = published
catalog["dataset_count"] = len(published)

catalog["publication_notice"] = (
    "Historical retail and simulated operational analytics. "
    "Customer-level RFM records excluded. "
    "This website does not represent live retailer operations."
)

write_json(catalog_path, catalog)

assert not any(
    "rfm" in path.name.lower()
    for path in DATA.rglob("*")
    if path.is_file()
)

print(f"Approved public datasets: {len(published)}")
print(f"Excluded datasets: {len(excluded)}")
print("PASS: Public export screening")

# ==================================================
# 2. REUSABLE FRONTEND PROJECT CONFIGURATION
# ==================================================

package = {
    "name": "nexusdw-intelligence",
    "version": "0.1.0",
    "private": True,
    "type": "module",
    "scripts": {
        "dev": "vite",
        "build": "tsc --noEmit && vite build",
        "preview": "vite preview",
        "typecheck": "tsc --noEmit"
    }
}

write_json(WEB / "package.json", package)

write_json(WEB / "tsconfig.json", {
    "compilerOptions": {
        "target": "ES2022",
        "useDefineForClassFields": True,
        "lib": ["ES2022", "DOM", "DOM.Iterable"],
        "module": "ESNext",
        "moduleResolution": "Bundler",
        "jsx": "react-jsx",
        "strict": True,
        "skipLibCheck": True,
        "isolatedModules": True,
        "noEmit": True,
        "resolveJsonModule": True,
        "allowSyntheticDefaultImports": True,
        "esModuleInterop": True,
        "types": ["vite/client"]
    },
    "include": ["src", "vite.config.ts"]
})

write(WEB / "vite.config.ts", """
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
  ],
  server: {
    host: 'localhost',
    port: 5173,
    strictPort: true,
  },
  build: {
    target: 'es2022',
    sourcemap: false,
  },
})
""")

write(WEB / "index.html", """
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport"
          content="width=device-width, initial-scale=1.0" />
    <meta name="theme-color" content="#ffffff" />
    <meta name="description"
          content="NexusDW Enterprise Data Warehouse and Intelligence Platform" />
    <title>NexusDW | Enterprise Intelligence</title>
    <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
""")

write(WEB / "public/favicon.svg", """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="14" fill="#2563eb"/>
  <g fill="none" stroke="#ffffff" stroke-width="3">
    <ellipse cx="32" cy="19" rx="17" ry="7"/>
    <path d="M15 19v25c0 9 34 9 34 0V19"/>
    <path d="M15 31c0 9 34 9 34 0"/>
  </g>
</svg>
""")

# ==================================================
# 3. SCALABLE DIRECTORY STRUCTURE
# ==================================================

directories = [
    "components/layout",
    "components/ui",
    "components/charts",
    "components/filters",
    "pages",
    "features/analytics",
    "features/warehouse",
    "features/sql",
    "features/pipelines",
    "features/quality",
    "features/benchmarks",
    "hooks",
    "lib",
    "types",
    "styles"
]

for directory in directories:

    (WEB / "src" / directory).mkdir(
        parents=True, exist_ok=True
    )

# ==================================================
# 4. DATA CONTRACTS AND LOADER
# ==================================================

write(WEB / "src/types/catalog.ts", """
export interface DataFile {
  url: string
  size_bytes: number
  sha256: string
}

export interface Dataset {
  name: string
  records: number
  columns: string[]
  data_origins: string[]
  parquet: DataFile
  json: DataFile
}

export interface Catalog {
  project: string
  version: string
  generated_at_utc: string
  historical_data_start: string
  historical_data_end: string
  currency: string
  data_notice: string
  publication_notice: string
  dataset_count: number
  datasets: Dataset[]
}

export type DataRow = Record<
  string,
  string | number | boolean | null
>
""")

write(WEB / "src/lib/data.ts", """
import type {
  Catalog,
  DataRow,
} from '../types/catalog'

function publicUrl(path: string): string {
  return import.meta.env.BASE_URL
    + path.replace(/^\\/+/, '')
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
""")

# ==================================================
# 5. CLEAN ENTERPRISE DESIGN SYSTEM
# ==================================================

write(WEB / "src/styles/index.css", """
@import "tailwindcss";

@theme {
  --color-brand-50: #eff6ff;
  --color-brand-100: #dbeafe;
  --color-brand-600: #2563eb;
  --color-brand-700: #1d4ed8;

  --font-sans: "Inter", "Segoe UI", sans-serif;
}

:root {
  font-family: "Inter", "Segoe UI", sans-serif;
  color: #0f172a;
  background: #f8fafc;
  font-synthesis: none;
  text-rendering: optimizeLegibility;
  -webkit-font-smoothing: antialiased;
}

body {
  margin: 0;
  min-width: 320px;
  min-height: 100vh;
}

button {
  cursor: pointer;
}

button:focus-visible,
a:focus-visible {
  outline: 2px solid #2563eb;
  outline-offset: 3px;
}

::selection {
  background: #dbeafe;
  color: #1e40af;
}
""")

# ==================================================
# 6. FIRST WORKING APPLICATION
# ==================================================

write(WEB / "src/App.tsx", """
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
} from './lib/data'

import type {
  Catalog,
  DataRow,
} from './types/catalog'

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
""")

write(WEB / "src/main.tsx", """
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import App from './App'
import './styles/index.css'

createRoot(
  document.getElementById('root')!
).render(
  <StrictMode>
    <App />
  </StrictMode>
)
""")

# ==================================================
# 7. FOUNDATION AUDIT
# ==================================================

summary = {
    "project": "NexusDW",
    "frontend_framework": "React",
    "language": "TypeScript",
    "build_tool": "Vite",
    "styling": "Tailwind CSS",
    "published_datasets": len(published),
    "excluded_datasets": excluded,
    "public_data_backup": str(backup),
    "frontend_directories_created": len(directories),
    "frontend_source_generated": True,
    "production_build_verified": False,
    "status": "FOUNDATION_GENERATED"
}

write_json(
    ROOT / "reports/web_foundation_summary.json",
    summary
)

print("=" * 75)
print(f"Frontend directories: {len(directories)}")
print(f"Published datasets: {len(published)}")
print(f"Excluded datasets: {len(excluded)}")
print("React foundation: GENERATED")
print("TypeScript configuration: GENERATED")
print("Vite configuration: GENERATED")
print("Tailwind design system: GENERATED")
print("Data loader: GENERATED")
print("Initial dashboard: GENERATED")
print("Public export screening: PASSED")
print("=" * 75)
