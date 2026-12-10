export const queryTemplates = [
  {
    name: 'Executive KPIs',
    category: 'Overview',
    sql: `SELECT
    metric_name,
    metric_value,
    metric_unit,
    data_origin
FROM mart_executive_kpis
ORDER BY metric_name;`,
  },
  {
    name: 'Monthly sales performance',
    category: 'Sales',
    sql: `SELECT
    year_month,
    ROUND(gross_sales, 2) AS gross_sales,
    ROUND(net_merchandise_sales, 2) AS net_sales,
    sales_orders
FROM mart_sales_monthly
ORDER BY year_month;`,
  },
  {
    name: 'Top 10 products',
    category: 'Sales',
    sql: `SELECT
    stock_code,
    product_description,
    ROUND(gross_sales, 2) AS gross_sales
FROM mart_sales_product
ORDER BY gross_sales DESC
LIMIT 10;`,
  },
  {
    name: 'Monthly sales growth',
    category: 'Advanced SQL',
    sql: `WITH monthly AS (
    SELECT
        year_month,
        gross_sales,
        LAG(gross_sales) OVER (
            ORDER BY year_month
        ) AS previous_sales
    FROM mart_sales_monthly
)
SELECT
    year_month,
    ROUND(gross_sales, 2) AS sales,
    ROUND(
        100.0 * (gross_sales - previous_sales)
        / NULLIF(previous_sales, 0),
        2
    ) AS growth_pct
FROM monthly
ORDER BY year_month;`,
  },
  {
    name: 'Running sales total',
    category: 'Advanced SQL',
    sql: `SELECT
    year_month,
    gross_sales,
    SUM(gross_sales) OVER (
        ORDER BY year_month
        ROWS BETWEEN UNBOUNDED PRECEDING
        AND CURRENT ROW
    ) AS cumulative_sales
FROM mart_sales_monthly
ORDER BY year_month;`,
  },
  {
    name: 'Sales by country',
    category: 'Sales',
    sql: `SELECT
    country_name,
    gross_sales,
    ROUND(
        gross_sales * 100.0
        / NULLIF(SUM(gross_sales) OVER (), 0),
        2
    ) AS contribution_pct
FROM mart_sales_country
ORDER BY gross_sales DESC;`,
  },
  {
    name: 'Warehouse capacity',
    category: 'Inventory',
    sql: `SELECT
    warehouse_id,
    city,
    capacity,
    closing_quantity,
    capacity_utilization_pct
FROM mart_inventory_warehouse
ORDER BY capacity_utilization_pct DESC;`,
  },
  {
    name: 'Carrier performance ranking',
    category: 'Logistics',
    sql: `SELECT
    carrier_name,
    shipments,
    on_time_rate_pct,
    DENSE_RANK() OVER (
        ORDER BY on_time_rate_pct DESC
    ) AS carrier_rank
FROM mart_logistics_carrier
ORDER BY carrier_rank;`,
  },
  {
    name: 'Weighted delivery rate',
    category: 'Logistics',
    sql: `SELECT
    SUM(shipments) AS shipments,
    SUM(on_time_shipments) AS on_time,
    SUM(late_shipments) AS late,
    ROUND(
        100.0 * SUM(on_time_shipments)
        / NULLIF(SUM(shipments), 0),
        2
    ) AS on_time_pct
FROM mart_logistics_monthly;`,
  },
  {
    name: 'Simulated financial ledger',
    category: 'Finance',
    sql: `SELECT
    year_month,
    simulated_expenses,
    simulated_other_income,
    net_ledger_amount
FROM mart_finance_monthly
ORDER BY year_month;`,
  },
  {
    name: 'Outstanding supplier value',
    category: 'Procurement',
    sql: `SELECT
    supplier_name,
    purchase_orders,
    outstanding_value,
    rejection_rate_pct
FROM mart_procurement_supplier
ORDER BY outstanding_value DESC
LIMIT 20;`,
  },
  {
    name: 'Procurement fulfillment',
    category: 'Procurement',
    sql: `SELECT
    SUM(purchase_orders) AS purchase_orders,
    SUM(received_quantity) AS received_units,
    ROUND(
        SUM(received_quantity) * 100.0
        / NULLIF(SUM(active_ordered_quantity), 0),
        2
    ) AS fulfillment_pct
FROM mart_procurement_monthly;`,
  },
]
