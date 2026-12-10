import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowUpRight, BookOpen } from 'lucide-react'

import PageHeader from '../../components/ui/PageHeader'

const sections = [
  {
    title: 'Project overview',
    text: 'NexusDW is an enterprise data warehouse and intelligence portfolio project.',
    items: [
      'Historical retail analytics',
      'Simulated operational departments',
      'Dimensional warehouse',
      'Browser-based analytical workspace',
    ],
    route: '/workspace',
  },
  {
    title: 'Data sources',
    text: 'Historical retail and simulated operations are explicitly separated.',
    items: [
      'UCI Online Retail II',
      '1,067,371 historical invoice-line records',
      '500,000 simulated operational records',
      'Historical reporting period: December 2009–December 2011',
      'Currency: GBP',
    ],
    route: '/workspace/explorer',
  },
  {
    title: 'Warehouse architecture',
    text: 'Medallion architecture combined with dimensional modeling.',
    items: [
      'Bronze: source-aligned records',
      'Silver: validated and standardized data',
      'Gold: dimensions and fact tables',
      'Marts: analytical aggregates',
      'Audit and quarantine schemas',
    ],
    route: '/workspace/architecture',
  },
  {
    title: 'Data quality',
    text: 'Reproducible tests and analytical validation artifacts.',
    items: [
      'Primary and foreign key validation',
      'Source-to-target reconciliation',
      'dbt data tests',
      'Cross-format export comparisons',
      'Executive KPI regression checks',
    ],
    route: '/workspace/quality',
  },
  {
    title: 'SQL workspace',
    text: 'Browser-local DuckDB analytical execution over published datasets.',
    items: [
      'Published Parquet datasets',
      'Read-only query interface',
      'CTEs and window functions',
      'Query templates and history',
      'Result limits and CSV downloads',
    ],
    route: '/workspace/sql',
  },
  {
    title: 'Performance methodology',
    text: 'Recorded comparisons between Gold warehouse queries and materialized marts.',
    items: [
      'Equivalent analytical results',
      'Warm-cache measurements',
      'Five measured executions per variant',
      'Local PostgreSQL execution times',
      'No guaranteed production speedup',
    ],
    route: '/workspace/performance',
  },
  {
    title: 'Data governance',
    text: 'Public analytical exports are separated from the private warehouse.',
    items: [
      'No database credentials published',
      'Customer-level RFM export excluded',
      'Source provenance preserved',
      'Simulated ledger is not business profit',
      'Historical replay is not live monitoring',
    ],
    route: '/workspace/explorer',
  },
  {
    title: 'Technology stack',
    text: 'An integrated data engineering and analytical frontend stack.',
    items: [
      'Python and SQL',
      'PostgreSQL',
      'dbt',
      'Power BI',
      'Parquet and DuckDB-Wasm',
      'React, TypeScript and Vite',
    ],
    route: '/workspace/architecture',
  },
]

export default function Documentation() {
  const [selected, setSelected] = useState(0)
  const section = sections[selected]

  return (
    <div className="workspace-page animate-appear">

      <PageHeader
        title="Documentation"
        subtitle="Understand how NexusDW works."
      />

      <div className="developer-layout">

        <aside className="dataset-sidebar">
          <div className="developer-sidebar-title">
            <BookOpen size={17} /> Contents
          </div>

          {sections.map((item, index) => (
            <button
              key={item.title}
              className={
                'dataset-list-item ' +
                (selected === index ? 'active' : '')
              }
              onClick={() => setSelected(index)}
            >
              {item.title}
            </button>
          ))}
        </aside>

        <article className="documentation-content">

          <h2>{section.title}</h2>
          <p>{section.text}</p>

          <div className="documentation-items">
            {section.items.map(item => (
              <div key={item}>{item}</div>
            ))}
          </div>

          <Link className="bi-control" to={section.route}>
            Explore module <ArrowUpRight size={15} />
          </Link>

          {selected === 1 && (
            <p className="documentation-source">
              Original source:{' '}
              <a
                href="https://archive.ics.uci.edu/dataset/502/online+retail+ii"
                target="_blank"
                rel="noreferrer"
              >
                UCI Online Retail II
              </a>
            </p>
          )}

          <div className="documentation-pagination">

            <button
              className="bi-control"
              disabled={selected === 0}
              onClick={() => setSelected(value => value - 1)}
            >
              Previous
            </button>

            <span>{selected + 1} / {sections.length}</span>

            <button
              className="bi-control"
              disabled={selected === sections.length - 1}
              onClick={() => setSelected(value => value + 1)}
            >
              Next
            </button>

          </div>

        </article>

      </div>

    </div>
  )
}
