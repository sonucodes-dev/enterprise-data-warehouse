import {
  useEffect,
  useRef,
  useState,
} from 'react'

import {
  Search,
  ArrowRight,
  House,
} from 'lucide-react'

import { useNavigate } from 'react-router-dom'
import { allNavigation } from '../../lib/navigation'

interface Props {
  open: boolean
  onClose: () => void
}

export default function CommandPalette({
  open,
  onClose,
}: Props) {
  const [query, setQuery] = useState('')
  const [selected, setSelected] = useState(0)

  const inputRef = useRef<HTMLInputElement>(null)
  const navigate = useNavigate()

  const options = [
    ...allNavigation,
    {
      label: 'Landing page',
      path: '/',
      icon: House,
    },
  ].filter(item =>
    item.label.toLowerCase()
      .includes(query.toLowerCase())
  )

  useEffect(() => {
    if (open) {
      setQuery('')
      setSelected(0)
      inputRef.current?.focus()
    }
  }, [open])

  function choose(path: string) {
    navigate(path)
    onClose()
  }

  if (!open) return null

  return (
    <div
      className="command-overlay"
      onMouseDown={event => {
        if (event.target === event.currentTarget) {
          onClose()
        }
      }}
    >
      <section
        className="command-palette"
        role="dialog"
        aria-modal="true"
        aria-label="Workspace navigation"
        onKeyDown={event => {
          if (event.key === 'Escape') {
            onClose()
          }

          if (event.key === 'ArrowDown') {
            event.preventDefault()

            setSelected(i =>
              Math.min(i + 1, options.length - 1)
            )
          }

          if (event.key === 'ArrowUp') {
            event.preventDefault()
            setSelected(i => Math.max(i - 1, 0))
          }

          if (
            event.key === 'Enter' &&
            options[selected]
          ) {
            event.preventDefault()
            choose(options[selected].path)
          }
        }}
      >
        <div className="command-search">
          <Search size={19} />

          <input
            ref={inputRef}
            value={query}
            placeholder="Search or jump to..."
            onChange={event => {
              setQuery(event.target.value)
              setSelected(0)
            }}
          />

          <button onClick={onClose}>
            <kbd>Esc</kbd>
          </button>
        </div>

        <div className="command-results">
          <small>QUICK NAVIGATION</small>

          {options.map((item, index) => {
            const Icon = item.icon

            return (
              <button
                key={item.path}
                className={
                  'command-item ' +
                  (index === selected ? 'selected' : '')
                }
                onMouseEnter={() => setSelected(index)}
                onClick={() => choose(item.path)}
              >
                <Icon size={16} />
                <span>{item.label}</span>
                <ArrowRight size={14} />
              </button>
            )
          })}

          {!options.length && (
            <p className="command-empty">
              No matching pages.
            </p>
          )}
        </div>

        <footer className="command-footer">
          <span>↑ ↓ Navigate</span>
          <span>Enter Open</span>
          <span>Esc Close</span>
        </footer>
      </section>
    </div>
  )
}
