import {
  LayoutDashboard,
  ChartNoAxesCombined,
  Database,
  Terminal,
  Layers,
  Workflow,
  ShieldCheck,
  Gauge,
  History,
  BookOpen,
  ShoppingCart,
  Warehouse,
  Truck,
  Wallet,
  Package,
} from 'lucide-react'

export const navigation = [
  {
    group: 'Workspace',
    items: [
      {
        label: 'Overview',
        path: '/workspace',
        icon: LayoutDashboard,
      },
      {
        label: 'Analytics',
        path: '/workspace/analytics',
        icon: ChartNoAxesCombined,
      },
      {
        label: 'Data explorer',
        path: '/workspace/explorer',
        icon: Database,
      },
      {
        label: 'SQL workspace',
        path: '/workspace/sql',
        icon: Terminal,
      },
    ],
  },
  {
    group: 'Business intelligence',
    items: [
      {
        label: 'Sales',
        path: '/workspace/sales',
        icon: ShoppingCart,
      },
      {
        label: 'Inventory',
        path: '/workspace/inventory',
        icon: Warehouse,
      },
      {
        label: 'Logistics',
        path: '/workspace/logistics',
        icon: Truck,
      },
      {
        label: 'Finance',
        path: '/workspace/finance',
        icon: Wallet,
      },
      {
        label: 'Procurement',
        path: '/workspace/procurement',
        icon: Package,
      },
    ],
  },
  {
    group: 'Engineering',
    items: [
      {
        label: 'Architecture',
        path: '/workspace/architecture',
        icon: Layers,
      },
      {
        label: 'Pipelines',
        path: '/workspace/pipelines',
        icon: Workflow,
      },
      {
        label: 'Data quality',
        path: '/workspace/quality',
        icon: ShieldCheck,
      },
      {
        label: 'Performance',
        path: '/workspace/performance',
        icon: Gauge,
      },
      {
        label: 'Historical replay',
        path: '/workspace/replay',
        icon: History,
      },
    ],
  },
  {
    group: 'Resources',
    items: [
      {
        label: 'Documentation',
        path: '/workspace/docs',
        icon: BookOpen,
      },
    ],
  },
]

export const allNavigation = navigation.flatMap(
  group => group.items
)
