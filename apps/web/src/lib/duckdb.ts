import * as duckdb from '@duckdb/duckdb-wasm'





import workerMvp from
  '@duckdb/duckdb-wasm/dist/duckdb-browser-mvp.worker.js?url'

import workerEh from
  '@duckdb/duckdb-wasm/dist/duckdb-browser-eh.worker.js?url'

import { loadCatalog } from './data'
import type { DataRow } from '../types/catalog'

const bundles: duckdb.DuckDBBundles = {
  mvp: {
    mainModule: 'https://cdn.jsdelivr.net/npm/@duckdb/duckdb-wasm@1.32.0/dist/duckdb-mvp.wasm',
    mainWorker: workerMvp,
  },
  eh: {
    mainModule: 'https://cdn.jsdelivr.net/npm/@duckdb/duckdb-wasm@1.32.0/dist/duckdb-eh.wasm',
    mainWorker: workerEh,
  },
}

export interface QueryResult {
  columns: string[]
  rows: DataRow[]
  elapsedMs: number
  truncated: boolean
}

export const RESULT_LIMIT = 5000

let database: duckdb.AsyncDuckDB | undefined
let initializing: Promise<duckdb.AsyncDuckDB> | undefined
let generation = 0
let executing = false

function quoteIdentifier(value: string) {
  return '"' + value.replaceAll('"', '""') + '"'
}

function quoteLiteral(value: string) {
  return "'" + value.replaceAll("'", "''") + "'"
}

function normalize(value: unknown):
  string | number | boolean | null {

  if (value === null || value === undefined) {
    return null
  }

  if (typeof value === 'bigint') {
    return value.toString()
  }

  if (
    typeof value === 'number' ||
    typeof value === 'string' ||
    typeof value === 'boolean'
  ) {
    return value
  }

  if (value instanceof Date) {
    return value.toISOString()
  }

  try {
    return String(value)
  } catch {
    return '[Complex value]'
  }
}

async function createDatabase(
  onProgress?: (message: string) => void,
) {
  const currentGeneration = generation

  onProgress?.('Starting analytical engine...')

  const bundle = await duckdb.selectBundle(bundles)

  if (!bundle.mainWorker) {
    throw new Error('DuckDB worker unavailable')
  }

  const worker = new Worker(bundle.mainWorker)

  const db = new duckdb.AsyncDuckDB(
    new duckdb.ConsoleLogger(),
    worker,
  )

  try {
    await db.instantiate(
      bundle.mainModule,
      bundle.pthreadWorker,
    )

    if (currentGeneration !== generation) {
      throw new Error('Engine initialization cancelled')
    }

    database = db

    await db.open({
      query: {
        castDecimalToDouble: true,
      },
    })

    const catalog = await loadCatalog()
    const connection = await db.connect()

    try {
      onProgress?.('Loading Parquet extension...')

      await connection.query('INSTALL parquet')
      await connection.query('LOAD parquet')

      // Disable automatic extension installation/loading.
      // Only the bundled local analytical engine is needed.
      await connection.query(
        'SET autoinstall_known_extensions = false'
      )

      await connection.query(
        'SET autoload_known_extensions = false'
      )

      for (
        let index = 0;
        index < catalog.datasets.length;
        index++
      ) {
        if (currentGeneration !== generation) {
          throw new Error('Engine initialization cancelled')
        }

        const dataset = catalog.datasets[index]

        if (!/^[a-z][a-z0-9_]*$/.test(dataset.name)) {
          throw new Error(
            'Invalid dataset name: ' + dataset.name
          )
        }

        onProgress?.(
          `Preparing dataset ${index + 1} / ` +
          catalog.datasets.length
        )

        const url = new URL(
          dataset.parquet.url,
          window.location.origin + import.meta.env.BASE_URL,
        )

        if (url.origin !== window.location.origin) {
          throw new Error('External dataset URL rejected')
        }

        const response = await fetch(url)

        if (!response.ok) {
          throw new Error(
            'Could not load ' + dataset.name
          )
        }

        const bytes = new Uint8Array(
          await response.arrayBuffer()
        )

        if (bytes.byteLength !== dataset.parquet.size_bytes) {
          throw new Error(
            'Dataset size mismatch: ' + dataset.name
          )
        }

        const filename = dataset.name + '.parquet'

        await db.registerFileBuffer(filename, bytes)

        await connection.query(
          `CREATE TABLE ${quoteIdentifier(dataset.name)}
           AS SELECT *
           FROM read_parquet(${quoteLiteral(filename)})`
        )

        await db.dropFile(filename)
      }

      // Restrict external access after local files are registered.
      // If the installed engine cannot apply this setting,
      // initialization fails rather than silently weakening it.
      await connection.query(
        'SET enable_external_access = false'
      )

      // Smoke test the registered views.
      const result = await connection.query(
        'SELECT COUNT(*) AS records FROM mart_executive_kpis'
      )

      const count = Number(
        result.toArray()[0]?.records ?? 0
      )

      if (count !== 15) {
        throw new Error(
          'Executive dataset smoke test failed: ' + count
        )
      }

    } finally {
      await connection.close()
    }

    if (currentGeneration !== generation) {
      throw new Error('Engine initialization cancelled')
    }

    onProgress?.('Engine ready')

    return db

  } catch (error) {
    if (database === db) {
      database = undefined
    }

    await db.terminate().catch(() => {})

    throw error
  }
}

export async function getDatabase(
  onProgress?: (message: string) => void,
) {
  if (!initializing) {
    const pending = createDatabase(onProgress)

    initializing = pending

    pending.catch(() => {
      if (initializing === pending) {
        initializing = undefined
      }
    })
  }

  return initializing
}

export async function resetDatabase() {
  generation++

  const current = database

  database = undefined
  initializing = undefined
  executing = false

  if (current) {
    await current.terminate().catch(() => {})
  }
}

export async function executeQuery(
  sql: string,
  onProgress?: (message: string) => void,
): Promise<QueryResult> {

  if (executing) {
    throw new Error('Another query is already running')
  }

  // Accept a single SELECT or WITH query.
  // This is a usability restriction, not a standalone
  // SQL security sandbox.
  const statement = sql.trim().replace(/;$/, '').trim()

  if (!/^(SELECT|WITH)\b/i.test(statement)) {
    throw new Error(
      'Only SELECT and WITH queries are supported.'
    )
  }

  if (statement.includes(';')) {
    throw new Error(
      'Run one SQL statement at a time.'
    )
  }

  if (
    /\b(INSTALL|LOAD|ATTACH|DETACH|COPY|EXPORT|IMPORT|PRAGMA|CALL|SET|CREATE|DROP|ALTER|INSERT|UPDATE|DELETE|MERGE|REPLACE)\b/i
      .test(statement)
  ) {
    throw new Error(
      'Use read-only analytical SQL in this workspace.'
    )
  }

  executing = true

  const currentGeneration = generation

  let timeout: ReturnType<typeof setTimeout> | undefined
  let connection: duckdb.AsyncDuckDBConnection | undefined

  try {
    const db = await getDatabase(onProgress)

    if (currentGeneration !== generation) {
      throw new Error('Query cancelled')
    }

    connection = await db.connect()

    onProgress?.('Executing query...')

    const start = performance.now()

    const execution = connection.query(
      `SELECT *
       FROM (${statement}) AS nexus_result
       LIMIT ${RESULT_LIMIT + 1}`
    )

    const deadline = new Promise<never>((_, reject) => {
      timeout = setTimeout(() => {
        reject(new Error(
          'Query exceeded the 20-second execution limit.'
        ))

        void resetDatabase()
      }, 20000)
    })

    const result = await Promise.race([
      execution,
      deadline,
    ])

    const elapsedMs = performance.now() - start

    const columns = result.schema.fields.map(
      field => field.name
    )

    const truncated = result.numRows > RESULT_LIMIT

    const rows = result.toArray()
      .slice(0, RESULT_LIMIT)
      .map(row =>
        Object.fromEntries(
          columns.map(column => [
            column,
            normalize(row[column]),
          ])
        ) as DataRow
      )

    return {
      columns,
      rows,
      elapsedMs,
      truncated,
    }

  } finally {
    if (timeout) clearTimeout(timeout)

    if (currentGeneration === generation) {
      executing = false

      if (connection) {
        await connection.close().catch(() => {})
      }
    }
  }
}
