import { Link } from 'react-router-dom'
import { ArrowUpRight } from 'lucide-react'

import PageHeader from '../../components/ui/PageHeader'
import { navigation } from '../../lib/navigation'

export default function Analytics() {
  const modules = navigation.find(
    group => group.group === 'Business intelligence'
  )?.items ?? []

  return (
    <div className="workspace-page animate-appear">
      <PageHeader
        title="Analytics"
        subtitle="Explore each business domain."
      />

      <div className="analytics-directory">
        {modules.map(item => {
          const Icon = item.icon

          return (
            <Link
              key={item.path}
              to={item.path}
              className="analytics-directory-item"
            >
              <Icon size={23} />
              <h2>{item.label}</h2>
              <ArrowUpRight size={18} />
            </Link>
          )
        })}
      </div>
    </div>
  )
}
