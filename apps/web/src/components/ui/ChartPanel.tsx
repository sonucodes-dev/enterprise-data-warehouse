import type { ReactNode } from 'react'
import { useEffect, useState } from 'react'
import { Maximize2, X } from 'lucide-react'

interface Props {
  title: string
  subtitle?: string
  children: ReactNode
  className?: string
}

export default function ChartPanel({
  title,
  subtitle,
  children,
  className = '',
}: Props) {
  const [expanded, setExpanded] = useState(false)

  useEffect(() => {
    if (!expanded) return

    function escape(event: KeyboardEvent) {
      if (event.key === 'Escape') setExpanded(false)
    }

    window.addEventListener('keydown', escape)

    return () => {
      window.removeEventListener('keydown', escape)
    }
  }, [expanded])

  return (
    <>
      <section className={'analysis-panel ' + className}>
        <header className="analysis-panel-header">
          <div>
            <h2>{title}</h2>
            {subtitle && <p>{subtitle}</p>}
          </div>

          <button
            className="workspace-icon-button"
            onClick={() => setExpanded(true)}
            aria-label={'Expand ' + title}
            title="Expand chart"
          >
            <Maximize2 size={15} />
          </button>
        </header>

        {!expanded && children}
      </section>

      {expanded && (
        <div
          className="chart-modal-overlay"
          onMouseDown={event => {
            if (event.target === event.currentTarget) {
              setExpanded(false)
            }
          }}
        >
          <section
            role="dialog"
            aria-modal="true"
            aria-label={title}
            className="chart-modal"
          >
            <header className="analysis-panel-header">
              <h2>{title}</h2>

              <button
                className="workspace-icon-button"
                onClick={() => setExpanded(false)}
                aria-label="Close expanded chart"
              >
                <X size={20} />
              </button>
            </header>

            {children}
          </section>
        </div>
      )}
    </>
  )
}
