import type { DataRow } from '../../types/catalog'
import type { Format } from '../../lib/analytics'
import type { Series } from '../../components/charts/BusinessChart'
import type { TableColumn } from '../../components/ui/AnalyticsTable'

import {
  sum,
  ratio,
  ranked,
  aggregateBy,
  numeric,
} from '../../lib/analytics'

type DatasetMap = Record<string, DataRow[]>

export interface Metric {
  label: string
  value: number
  format: Format
  condition?: 'neutral' | 'positive' | 'negative' | 'warning'
  detail?: string
}

export interface ChartSpec {
  title: string
  dataset: string
  category: string
  series: Series[]
  kind: 'line' | 'bar' | 'horizontal' | 'donut'
  format: Format
  period?: boolean
  fullPeriod?: boolean
  limit?: number
  sort?: string
  categoryColors?: Record<string, string>
}

export interface TableSpec {
  title: string
  dataset: string
  columns: TableColumn[]
}

export interface BusinessConfig {
  title: string
  subtitle: string
  monthlyDataset: string
  datasets: string[]
  metrics: (monthly: DataRow[], all: DatasetMap) => Metric[]
  charts: ChartSpec[]
  tables: TableSpec[]
  disclosure: string
}

const blue = 'var(--chart-primary)'
const teal = 'var(--chart-secondary)'
const green = 'var(--chart-positive)'
const red = 'var(--chart-negative)'
const amber = 'var(--chart-warning)'
const purple = 'var(--chart-tertiary)'

const s = (
  field: string,
  label: string,
  color = blue,
): Series => ({ field, label, color })

const c = (
  key: string,
  label: string,
  format?: Format,
): TableColumn => ({ key, label, format })

const m = (
  label: string,
  value: number,
  format: Format,
  detail?: string,
): Metric => ({ label, value, format, detail })

function executive(all: DatasetMap, name: string) {
  return numeric(
    all.mart_executive_kpis?.find(
      row => row.metric_name === name
    )?.metric_value
  )
}

export const configs: Record<string, BusinessConfig> = {

  sales: {
    title: 'Sales',
    subtitle: 'Historical retail performance.',
    monthlyDataset: 'mart_sales_monthly',

    datasets: [
      'mart_sales_monthly',
      'mart_sales_country',
      'mart_sales_product',
      'mart_executive_kpis',
    ],

    metrics: (rows, all) => [
      m('Gross sales', sum(rows, 'gross_sales'), 'currency'),

      m(
        'Net merchandise sales',
        sum(rows, 'net_merchandise_sales'),
        'currency',
      ),

      {
        ...m(
          'Cancellation value',
          sum(rows, 'cancellation_value'),
          'currency',
        ),
        condition: 'negative',
      },

      m(
        'Known customers',
        executive(all, 'retail_known_customers'),
        'number',
        'Full-period distinct customers',
      ),
    ],

    charts: [
      {
        title: 'Sales over time',
        dataset: 'mart_sales_monthly',
        category: 'year_month',
        series: [
          s('gross_sales', 'Gross sales'),
          s('net_merchandise_sales', 'Net merchandise sales', teal),
        ],
        kind: 'line',
        format: 'currency',
        period: true,
      },
      {
        title: 'Top countries by sales',
        dataset: 'mart_sales_country',
        category: 'country_name',
        series: [s('gross_sales', 'Gross sales')],
        kind: 'horizontal',
        format: 'currency',
        limit: 8,
        sort: 'gross_sales',
        fullPeriod: true,
      },
      {
        title: 'Monthly sales orders',
        dataset: 'mart_sales_monthly',
        category: 'year_month',
        series: [s('sales_orders', 'Orders', purple)],
        kind: 'bar',
        format: 'number',
        period: true,
      },
      {
        title: 'Cancellation value',
        dataset: 'mart_sales_monthly',
        category: 'year_month',
        series: [s('cancellation_value', 'Cancellations', red)],
        kind: 'line',
        format: 'currency',
        period: true,
      },
    ],

    tables: [
      {
        title: 'Product performance',
        dataset: 'mart_sales_product',
        columns: [
          c('stock_code', 'Product'),
          c('product_description', 'Description'),
          c('sales_orders', 'Orders', 'number'),
          c('units_sold', 'Units', 'number'),
          c('gross_sales', 'Gross sales', 'currency'),
        ],
      },
      {
        title: 'Country performance',
        dataset: 'mart_sales_country',
        columns: [
          c('country_name', 'Country'),
          c('sales_orders', 'Orders', 'number'),
          c('known_customers', 'Customers', 'number'),
          c('gross_sales', 'Gross sales', 'currency'),
          c('average_order_value', 'Avg. order value', 'currency'),
        ],
      },
    ],

    disclosure:
      'Historical UCI retail data. December 2011 is a partial month. Distinct customers are not summed across months.',
  },

  inventory: {
    title: 'Inventory',
    subtitle: 'Stock and warehouse operations.',
    monthlyDataset: 'mart_inventory_monthly',

    datasets: [
      'mart_inventory_monthly',
      'mart_inventory_warehouse',
      'analytics_08_inventory_stock_alerts',
      'mart_executive_kpis',
    ],

    metrics: (rows, all) => [
      m(
        'Closing inventory',
        executive(all, 'inventory_closing_units'),
        'number',
        'Full-period stock balance',
      ),
      m(
        'Capacity utilization',
        executive(all, 'inventory_capacity_utilization'),
        'percent',
        'Full-period warehouse snapshot',
      ),
      m(
        'Inventory movements',
        sum(rows, 'movement_count'),
        'number',
      ),
      {
        ...m('Damage value', sum(rows, 'damage_value'), 'currency'),
        condition: 'negative',
      },
    ],

    charts: [
      {
        title: 'Monthly stock movement',
        dataset: 'derived_inventory_monthly',
        category: 'year_month',
        series: [
          s('inbound_quantity', 'Inbound', teal),
          s('outbound_quantity', 'Outbound', purple),
        ],
        kind: 'line',
        format: 'number',
        period: true,
      },
      {
        title: 'Closing stock by warehouse',
        dataset: 'mart_inventory_warehouse',
        category: 'warehouse_id',
        series: [s('closing_quantity', 'Stock', teal)],
        kind: 'bar',
        format: 'number',
        fullPeriod: true,
      },
      {
        title: 'Capacity utilization',
        dataset: 'mart_inventory_warehouse',
        category: 'warehouse_id',
        series: [
          s('capacity_utilization_pct', 'Utilization', blue),
        ],
        kind: 'horizontal',
        format: 'percent',
        fullPeriod: true,
      },
      {
        title: 'Inventory damage',
        dataset: 'derived_inventory_monthly',
        category: 'year_month',
        series: [s('damage_value', 'Damage', red)],
        kind: 'line',
        format: 'currency',
        period: true,
      },
    ],

    tables: [
      {
        title: 'Warehouse balances',
        dataset: 'mart_inventory_warehouse',
        columns: [
          c('warehouse_id', 'Warehouse'),
          c('city', 'City'),
          c('capacity', 'Capacity', 'number'),
          c('closing_quantity', 'Closing stock', 'number'),
          c('zero_stock_products', 'Zero-stock products', 'number'),
          c('capacity_utilization_pct', 'Utilization', 'percent'),
        ],
      },
    ],

    disclosure:
      'Simulated inventory data. Closing inventory and capacity figures represent the full-period stock snapshot, not historical as-of-date balances.',
  },

  logistics: {
    title: 'Logistics',
    subtitle: 'Shipments and delivery reliability.',
    monthlyDataset: 'mart_logistics_monthly',

    datasets: [
      'mart_logistics_monthly',
      'mart_logistics_carrier',
      'mart_logistics_country',
    ],

    metrics: rows => [
      m('Completed shipments', sum(rows, 'shipments'), 'number'),

      m(
        'On-time delivery',
        ratio(
          sum(rows, 'on_time_shipments'),
          sum(rows, 'shipments'),
        ),
        'percent',
      ),

      {
        ...m('Late shipments', sum(rows, 'late_shipments'), 'number'),
        condition: 'negative',
      },

      m('Shipping cost', sum(rows, 'shipping_cost'), 'currency'),
    ],

    charts: [
      {
        title: 'Monthly delivery outcomes',
        dataset: 'mart_logistics_monthly',
        category: 'year_month',
        series: [
          s('on_time_shipments', 'On time', green),
          s('late_shipments', 'Late', red),
        ],
        kind: 'bar',
        format: 'number',
        period: true,
      },
      {
        title: 'Delivery status',
        dataset: 'derived_delivery_status',
        category: 'status',
        series: [s('shipments', 'Shipments')],
        kind: 'donut',
        format: 'number',
        categoryColors: {
          'On time': green,
          'Late': red,
        },
      },
      {
        title: 'Carrier reliability',
        dataset: 'mart_logistics_carrier',
        category: 'carrier_id',
        series: [s('on_time_rate_pct', 'On-time delivery', teal)],
        kind: 'horizontal',
        format: 'percent',
        fullPeriod: true,
        sort: 'on_time_rate_pct',
        limit: 10,
      },
      {
        title: 'Monthly shipping cost',
        dataset: 'mart_logistics_monthly',
        category: 'year_month',
        series: [s('shipping_cost', 'Cost')],
        kind: 'line',
        format: 'currency',
        period: true,
      },
    ],

    tables: [
      {
        title: 'Carrier performance',
        dataset: 'mart_logistics_carrier',
        columns: [
          c('carrier_name', 'Carrier'),
          c('transport_mode', 'Transport'),
          c('shipments', 'Shipments', 'number'),
          c('on_time_rate_pct', 'On time', 'percent'),
          c('average_delivery_hours', 'Avg. hours', 'decimal'),
          c('shipping_cost', 'Shipping cost', 'currency'),
        ],
      },
      {
        title: 'Destination performance',
        dataset: 'mart_logistics_country',
        columns: [
          c('destination_country', 'Country'),
          c('shipments', 'Shipments', 'number'),
          c('on_time_rate_pct', 'On time', 'percent'),
          c('shipping_cost', 'Cost', 'currency'),
        ],
      },
    ],

    disclosure:
      'Simulated shipments. On-time delivery is calculated as a weighted rate using shipment totals.',
  },

  finance: {
    title: 'Finance',
    subtitle: 'Simulated financial ledger.',
    monthlyDataset: 'mart_finance_monthly',

    datasets: [
      'mart_finance_monthly',
      'mart_finance_department',
    ],

    metrics: rows => {
      const balance = sum(rows, 'net_ledger_amount')

      return [
        m('Expenses', sum(rows, 'simulated_expenses'), 'currency'),

        m(
          'Other income',
          sum(rows, 'simulated_other_income'),
          'currency',
        ),

        {
          ...m(
            'Net ledger balance',
            balance,
            'currency',
            'Not business profit',
          ),
          condition:
            balance < 0 ? 'negative'
            : balance > 0 ? 'positive'
            : 'neutral',
        },

        m(
          'Transactions',
          sum(rows, 'transaction_count'),
          'number',
        ),
      ]
    },

    charts: [
      {
        title: 'Monthly expenses',
        dataset: 'mart_finance_monthly',
        category: 'year_month',
        series: [s('simulated_expenses', 'Expenses', amber)],
        kind: 'line',
        format: 'currency',
        period: true,
      },
      {
        title: 'Expense categories',
        dataset: 'mart_finance_department',
        category: 'transaction_type',
        series: [s('expense_amount', 'Expenses')],
        kind: 'donut',
        format: 'currency',
        fullPeriod: true,
      },
      {
        title: 'Monthly other income',
        dataset: 'mart_finance_monthly',
        category: 'year_month',
        series: [s('simulated_other_income', 'Income', green)],
        kind: 'line',
        format: 'currency',
        period: true,
      },
      {
        title: 'Net ledger balance',
        dataset: 'mart_finance_monthly',
        category: 'year_month',
        series: [s('net_ledger_amount', 'Balance', red)],
        kind: 'bar',
        format: 'currency',
        period: true,
      },
    ],

    tables: [
      {
        title: 'Department ledger',
        dataset: 'mart_finance_department',
        columns: [
          c('department', 'Department'),
          c('transaction_type', 'Category'),
          c('transaction_count', 'Transactions', 'number'),
          c('income_amount', 'Income', 'currency'),
          c('expense_amount', 'Expenses', 'currency'),
          c('net_ledger_amount', 'Net amount', 'currency'),
        ],
      },
    ],

    disclosure:
      'Simulated ledger only. This is not a complete income statement, double-entry accounting system or business profitability analysis.',
  },

  procurement: {
    title: 'Procurement',
    subtitle: 'Purchase orders and supplier operations.',
    monthlyDataset: 'mart_procurement_monthly',

    datasets: [
      'mart_procurement_monthly',
      'mart_procurement_supplier',
      'mart_procurement_status',
    ],

    metrics: rows => [
      m('Purchase orders', sum(rows, 'purchase_orders'), 'number'),

      m('Ordered value', sum(rows, 'ordered_value'), 'currency'),

      m(
        'Fulfillment rate',
        ratio(
          sum(rows, 'received_quantity'),
          sum(rows, 'active_ordered_quantity'),
        ),
        'percent',
      ),

      m(
        'Outstanding value',
        sum(rows, 'outstanding_value'),
        'currency',
      ),
    ],

    charts: [
      {
        title: 'Ordered and accepted value',
        dataset: 'mart_procurement_monthly',
        category: 'year_month',
        series: [
          s('ordered_value', 'Ordered'),
          s('accepted_value', 'Accepted', teal),
        ],
        kind: 'line',
        format: 'currency',
        period: true,
      },
      {
        title: 'Purchase order status',
        dataset: 'mart_procurement_status',
        category: 'order_status',
        series: [s('purchase_orders', 'Orders')],
        kind: 'donut',
        format: 'number',
        fullPeriod: true,
        categoryColors: {
          RECEIVED: green,
          PARTIALLY_RECEIVED: blue,
          PENDING: amber,
          CANCELLED: red,
        },
      },
      {
        title: 'Monthly fulfillment',
        dataset: 'mart_procurement_monthly',
        category: 'year_month',
        series: [s('fulfillment_rate_pct', 'Fulfillment', teal)],
        kind: 'line',
        format: 'percent',
        period: true,
      },
      {
        title: 'Supplier outstanding value',
        dataset: 'mart_procurement_supplier',
        category: 'supplier_id',
        series: [s('outstanding_value', 'Outstanding', amber)],
        kind: 'horizontal',
        format: 'currency',
        sort: 'outstanding_value',
        limit: 10,
        fullPeriod: true,
      },
    ],

    tables: [
      {
        title: 'Supplier performance',
        dataset: 'mart_procurement_supplier',
        columns: [
          c('supplier_name', 'Supplier'),
          c('purchase_orders', 'Orders', 'number'),
          c('ordered_value', 'Ordered', 'currency'),
          c('outstanding_value', 'Outstanding', 'currency'),
          c('on_time_rate_pct', 'On time', 'percent'),
          c('rejection_rate_pct', 'Rejection', 'percent'),
        ],
      },
      {
        title: 'Purchase order lifecycle',
        dataset: 'mart_procurement_status',
        columns: [
          c('order_status', 'Status'),
          c('purchase_orders', 'Orders', 'number'),
          c('ordered_value', 'Ordered', 'currency'),
          c('accepted_value', 'Accepted', 'currency'),
          c('outstanding_value', 'Outstanding', 'currency'),
        ],
      },
    ],

    disclosure:
      'Simulated procurement data. Fulfillment uses received quantity divided by active ordered quantity, excluding cancelled orders.',
  },
}

export function buildDerived(
  all: DatasetMap,
  monthly: DataRow[],
  domain: string,
): DatasetMap {
  const result = { ...all }

  if (domain === 'inventory') {
    result.derived_inventory_monthly = aggregateBy(
      monthly,
      'year_month',
      [
        'inbound_quantity',
        'outbound_quantity',
        'net_quantity_change',
        'movement_count',
        'damage_value',
      ],
    )
  }

  if (domain === 'logistics') {
    result.derived_delivery_status = [
      {
        status: 'On time',
        shipments: sum(monthly, 'on_time_shipments'),
      },
      {
        status: 'Late',
        shipments: sum(monthly, 'late_shipments'),
      },
    ]
  }

  return result
}

export function chartRows(
  rows: DataRow[],
  chart: ChartSpec,
) {
  let result = [...rows]

  if (chart.category === 'year_month') {
    result.sort((a, b) =>
      String(a.year_month).localeCompare(String(b.year_month))
    )
  }

  if (chart.sort) {
    result = ranked(
      result,
      chart.sort,
      chart.limit ?? result.length,
    )
  } else if (chart.limit) {
    result = result.slice(0, chart.limit)
  }

  return result
}
