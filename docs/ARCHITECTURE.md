# System Architecture

Python ingestion feeds Bronze, Silver and Gold warehouse layers.

PostgreSQL provides dimensional storage. dbt produces analytical marts and automated tests.

Validated Parquet and JSON exports power React and DuckDB-Wasm. Power BI provides separate reporting.

GitHub Actions reconstructs the warehouse using temporary PostgreSQL infrastructure. Cloudflare Pages hosts the public application.
