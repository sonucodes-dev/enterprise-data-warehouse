import { useLocation } from 'react-router-dom'
import { allNavigation } from '../../lib/navigation'
import PageHeader from '../../components/ui/PageHeader'

export default function ModulePreview() {
  const { pathname } = useLocation()

  const item = allNavigation.find(
    option => option.path === pathname
  )

  const Icon = item?.icon

  return (
    <div className="workspace-page animate-appear">
      <PageHeader title={item?.label ?? 'Workspace'} />

      <div className="module-preview-state">
        {Icon && <Icon size={32} />}

        <h2>{item?.label ?? 'Module'}</h2>

        <p>
          This module is awaiting implementation.
        </p>

        <span>Development preview</span>
      </div>
    </div>
  )
}
