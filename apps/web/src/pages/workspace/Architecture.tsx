import { useState } from 'react'

import {
  Database,
  Layers,
  ArrowRight,
  Table2,
  ShieldCheck,
} from 'lucide-react'

import PageHeader from '../../components/ui/PageHeader'
import DataState from '../../components/ui/DataState'
import { useEngineering } from '../../hooks/useEngineering'

interface WarehouseTable {
  table_schema: string
  table_name: string
  table_type: string
}

interface Evidence {
  tables: WarehouseTable[]
  layers: {
    name: string
    description: string
  }[]
}

export default function Architecture() {
  const { data, loading, error } =
    useEngineering<Evidence>('architecture')

  const [selected, setSelected] = useState('gold')
  const [search, setSearch] = useState('')

  const tables = data?.tables.filter(table =>
    table.table_schema === selected &&
    table.table_name.toLowerCase()
      .includes(search.toLowerCase())
  ) ?? []

  return (
    <div className="workspace-page animate-appear">

      <PageHeader
        title="Architecture"
        subtitle="Every layer of the warehouse."
      />

      <DataState loading={loading} error={error} />

      {data && (
        <>
          <div className="eng-flow">
            {data.layers.map((layer, index) => (
              <div className="eng-flow-item" key={layer.name}>

                <button
                  className={
                    'eng-node ' +
                    (selected === layer.name.toLowerCase()
                      ? 'active' : '')
                  }
                  onClick={() => {
                    setSelected(layer.name.toLowerCase())
                    setSearch('')
                  }}
                >
                  <Layers size={21} />
                  <strong>{layer.name}</strong>
                  <span>{layer.description}</span>
                </button>

                {index < data.layers.length - 1 && (
                  <ArrowRight
                    size={17}
                    className="eng-flow-arrow"
                  />
                )}

              </div>
            ))}
          </div>

          <div className="eng-connected-services">
            <span><ShieldCheck size={16} /> Validation</span>
            <span><Database size={16} /> PostgreSQL</span>
            <span><Layers size={16} /> dbt transformations</span>
          </div>

          <div className="eng-schema-tabs">
            {[
              'sources', 'bronze', 'silver', 'gold',
              'marts', 'audit', 'quarantine',
            ].map(schema => (
              <button
                key={schema}
                className={selected === schema ? 'active' : ''}
                onClick={() => {
                  setSelected(schema)
                  setSearch('')
                }}
              >
                {schema}
              </button>
            ))}
          </div>

          <section className="analysis-panel">

            <header className="eng-panel-heading">
              <div>
                <h2>{selected}</h2>
                <p>{tables.length} matching warehouse objects</p>
              </div>

              {selected !== 'sources' && (
                <input
                  className="eng-input"
                  placeholder="Find table..."
                  aria-label="Find warehouse table"
                  value={search}
                  onChange={e => setSearch(e.target.value)}
                />
              )}
            </header>

            {selected === 'sources' ? (
              <div className="eng-object-grid">
                {[
                  ['Online Retail II', 'Historical retail · UCI'],
                  ['Inventory', 'Simulated · 200,000 movements'],
                  ['Logistics', 'Simulated · 150,000 events'],
                  ['Finance', 'Simulated · 100,000 records'],
                  ['Procurement', 'Simulated · 50,000 orders'],
                ].map(([name, detail]) => (
                  <div className="eng-object" key={name}>
                    <Database size={18} />
                    <strong>{name}</strong>
                    <span>{detail}</span>
                  </div>
                ))}
              </div>
            ) : (
              <div className="eng-object-grid">
                {tables.map(table => (
                  <div
                    className="eng-object"
                    key={table.table_name}
                  >
                    <Table2 size={17} />
                    <code>{table.table_name}</code>
                    <span>{table.table_type}</span>
                  </div>
                ))}
              </div>
            )}

            {selected !== 'sources' && !tables.length && (
              <p className="eng-empty">No matching objects.</p>
            )}

          </section>

          <p className="workspace-disclosure">
            Architecture reflects the exported local warehouse
            inventory. Private database access is not exposed.
          </p>
        </>
      )}
    </div>
  )
}
