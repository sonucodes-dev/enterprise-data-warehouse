# DuckDB-Wasm delivery

Installed version: 1.32.0

The application bundles its JavaScript workers locally.
WebAssembly binaries are retrieved from version-pinned
jsDelivr distribution URLs.

CDN base:

https://cdn.jsdelivr.net/npm/@duckdb/duckdb-wasm@1.32.0/dist/

This avoids the Cloudflare Pages individual static asset
limit of 25 MiB.

The Parquet extension may require access to the official
DuckDB extension distribution service.

SQL queries execute in the visitor's browser.
No private PostgreSQL connection is exposed.

Limitations:

- First initialization requires network access.
- CDN availability is an external dependency.
- Browser SQL runtime tests are required after upgrades.
- This configuration is not fully offline.
- Version pinning does not independently verify CDN contents.
