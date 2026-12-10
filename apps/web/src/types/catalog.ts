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
