# NexusDW

### Enterprise Data Warehouse & Intelligence Platform

**From raw data to enterprise intelligence.**

[Live Platform](https://nexusdw.pages.dev) | [Project Gallery](docs/SCREENSHOTS.md)

![Python](https://img.shields.io/badge/Python-3.13-blue)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-blue)
![dbt](https://img.shields.io/badge/dbt-Core-orange)
![React](https://img.shields.io/badge/React-TypeScript-blue)
![Power BI](https://img.shields.io/badge/Power-BI-yellow)
![Cloudflare](https://img.shields.io/badge/Cloudflare-Pages-orange)

## Overview

NexusDW is an end-to-end data engineering and business intelligence platform integrating historical retail data with simulated enterprise operations.

## Project Highlights

| Metric | Result |
|---|---:|
| Historical retail records | 1,067,371 |
| Simulated operational records | 500,000 |
| Total Bronze records | 1,596,544 |
| Gold warehouse tables | 16 |
| dbt models | 38 |
| Passing dbt tests | 186/186 |
| Analytical marts | 16 |
| Advanced SQL analyses | 12 |
| Public datasets | 27 |
| Verified analytical files | 54 |
| Power BI report pages | 7 |
| Verified HTTP routes | 16/16 |
| Average HTTP response | 50.32 ms |



<!-- NEXUSDW_SHOWCASE_START -->

## Platform showcase

<p align="center">
  <a href="https://nexusdw.pages.dev">
    <img src="docs/screenshots/landing-dark.webp" width="100%" alt="NexusDW landing page" />
  </a>
</p>

<details>
<summary>View light theme</summary>

![Light theme](docs/screenshots/landing-light.webp)

</details>

<table>
  <tr>
    <td width="50%" align="center">
      <strong>Executive overview - Dark</strong><br/>
      <img src="docs/screenshots/executive-overview-dark.webp" width="100%" alt="Executive overview - Dark" />
    </td>
    <td width="50%" align="center">
      <strong>Sales analytics</strong><br/>
      <img src="docs/screenshots/sales-analytics.webp" width="100%" alt="Sales analytics" />
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <strong>SQL workspace editor</strong><br/>
      <img src="docs/screenshots/sql-workspace.webp" width="100%" alt="SQL workspace editor" />
    </td>
    <td width="50%" align="center">
      <strong>Performance laboratory</strong><br/>
      <img src="docs/screenshots/performance.webp" width="100%" alt="Performance laboratory" />
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <strong>Historical replay</strong><br/>
      <img src="docs/screenshots/historical-replay.webp" width="100%" alt="Historical replay" />
    </td>
    <td width="50%" align="center">
      <strong>Power BI - Executive overview</strong><br/>
      <img src="docs/screenshots/powerbi-executive.webp" width="100%" alt="Power BI - Executive overview" />
    </td>
  </tr>
</table>

**[View the complete website and Power BI gallery](docs/SCREENSHOTS.md)**

<!-- NEXUSDW_SHOWCASE_END -->


## Architecture

Sources -> Python ETL -> Bronze -> Silver -> Gold -> dbt -> Analytical Marts -> Power BI and React.

## Features

- Medallion architecture and dimensional modeling.
- Automated ETL and data quality validation.
- Sales, inventory, logistics, finance and procurement analytics.
- Browser-local DuckDB SQL workspace.
- Data explorer and historical replay.
- GitHub Actions warehouse reconstruction.
- Cloudflare Pages deployment.

## Technology Stack

Python, SQL, PostgreSQL, dbt, Pandas, NumPy, PyArrow, Power BI, React, TypeScript, Vite, Tailwind CSS, DuckDB, Parquet, GitHub Actions and Cloudflare.

## Documentation

- [System Architecture](docs/ARCHITECTURE.md)
- [Data Governance](docs/DATA_GOVERNANCE.md)
- [Production Verification](docs/PRODUCTION_VERIFICATION.md)
- [Portfolio](docs/PORTFOLIO.md)
- [Screenshot Gallery](docs/SCREENSHOTS.md)

## Data Provenance

Historical retail data: UCI Online Retail II, licensed under CC BY 4.0.

https://archive.ics.uci.edu/dataset/502/online+retail+ii

Operational datasets are simulated. The finance ledger is not actual retailer profit. Historical replay is not live streaming.

Benchmark results are environment-specific. HTTP response times do not measure complete browser loading performance.

## Author

**Rohit Gowda | Jixu-Dev**

https://github.com/Jixu-Dev

