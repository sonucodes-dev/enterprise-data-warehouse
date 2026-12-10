import { Link, NavLink } from 'react-router-dom'

import {
  PanelLeft,
  Search,
  ArrowUpRight,
  House,
  X,
} from 'lucide-react'

import Wordmark from '../ui/Wordmark'
import { navigation } from '../../lib/navigation'

interface Props {
  collapsed: boolean
  mobileOpen: boolean
  onToggle: () => void
  onSearch: () => void
  onCloseMobile: () => void
}

export default function WorkspaceSidebar({
  collapsed,
  mobileOpen,
  onToggle,
  onSearch,
  onCloseMobile,
}: Props) {
  return (
    <aside
      className={
        'workspace-sidebar ' +
        (collapsed ? 'collapsed ' : '') +
        (mobileOpen ? 'mobile-open' : '')
      }
    >
      <div className="sidebar-brand">
        <Link to="/" aria-label="NexusDW home">
          <Wordmark compact={collapsed && !mobileOpen} />
        </Link>

        <button
          className="sidebar-collapse"
          onClick={onToggle}
          aria-label="Toggle sidebar"
          title="Toggle sidebar"
        >
          <PanelLeft size={17} />
        </button>

        <button
          className="sidebar-mobile-close"
          onClick={onCloseMobile}
          aria-label="Close navigation"
        >
          <X size={19} />
        </button>
      </div>

      <button
        className="sidebar-search"
        onClick={onSearch}
        aria-label="Search workspace"
      >
        <Search size={16} />
        <span>Search anything</span>
        <kbd>Ctrl K</kbd>
      </button>

      <nav className="sidebar-navigation">
        {navigation.map(group => (
          <section
            className="sidebar-group"
            key={group.group}
          >
            <h3>{group.group}</h3>

            {group.items.map(item => {
              const Icon = item.icon

              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  end={item.path === '/workspace'}
                  onClick={onCloseMobile}
                  title={item.label}
                  aria-label={item.label}
                  className={({ isActive }) =>
                    'sidebar-link ' +
                    (isActive ? 'active' : '')
                  }
                >
                  <Icon size={17} />
                  <span>{item.label}</span>
                </NavLink>
              )
            })}
          </section>
        ))}
      </nav>

      <div className="sidebar-bottom">
        <Link
          to="/"
          className="sidebar-link"
          title="Landing page"
        >
          <House size={16} />
          <span>Landing page</span>
        </Link>

        <a
          href="https://github.com/Jixu-Dev"
          target="_blank"
          rel="noreferrer"
          className="sidebar-link"
          title="GitHub profile"
        >
          <ArrowUpRight size={16} />
          <span>GitHub</span>
        </a>

        <div className="sidebar-version">
          NexusDW / v0.1
        </div>
      </div>
    </aside>
  )
}
