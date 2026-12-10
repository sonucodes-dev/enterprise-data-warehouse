import {
  ArrowUpRight,
  ArrowRight,
  Layers,
  Check,
  Terminal,
} from 'lucide-react'

import Wordmark from '../components/ui/Wordmark'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import ThemeToggle from '../components/ui/ThemeToggle'
import MetricCard from '../components/ui/MetricCard'
import Reveal from '../components/ui/Reveal'
import SectionHeading from '../components/ui/SectionHeading'
import ProductShowcase from '../components/ui/ProductShowcase'

export default function DesignPreview() {
  return (
    <div className="min-h-screen bg-background text-foreground">

      <header
        className="sticky top-0 z-50 border-b border-border
                   bg-background"
      >
        <nav
          className="content-container flex h-[72px]
                     items-center justify-between"
        >
          <Wordmark />

          <div className="flex items-center gap-3">
            <ThemeToggle />

            <Button
              variant="secondary"
              onClick={() => {
                document.getElementById('components')
                  ?.scrollIntoView({
                    behavior: 'smooth',
                  })
              }}
            >
              Components
              <ArrowUpRight size={14} />
            </Button>
          </div>
        </nav>
      </header>

      <main className="content-container">

        <section
          className="animate-enter flex min-h-[460px]
                     flex-col items-center justify-center
                     gap-8 py-24 text-center"
        >
          <Wordmark className="!w-[260px] sm:!w-[380px]" />

          <p className="text-sm text-muted">
            Design system preview
          </p>

          <h1
            className="max-w-3xl text-4xl font-medium
                       leading-[1.08] tracking-[-0.055em]
                       sm:text-6xl"
          >
            Every layer of data.
            <br />
            <span className="text-muted">
              One intelligence platform.
            </span>
          </h1>

          <Button
            size="lg"
            onClick={() => {
              document.getElementById('components')
                ?.scrollIntoView({
                  behavior: 'smooth',
                })
            }}
          >
            Explore design
            <ArrowRight size={16} />
          </Button>
        </section>

        <section
          id="components"
          className="border-t border-border py-24"
        >
          <Reveal>
            <SectionHeading
              title="Clarity in every metric."
              subtitle="Color only where it means something."
            />
          </Reveal>

          <div
            className="mt-12 grid grid-cols-1
                       gap-4 sm:grid-cols-2 lg:grid-cols-4"
          >
            <MetricCard
              label="Gross sales"
              value="£20.11M"
              detail="Historical retail"
            />

            <MetricCard
              label="Net ledger balance"
              value="-£46.41M"
              condition="negative"
              detail="Simulated ledger, not profit"
            />

            <MetricCard
              label="dbt tests"
              value="186 / 186"
              condition="positive"
              detail="Recorded validation result"
            />

            <MetricCard
              label="Purchase orders"
              value="50,000"
              detail="Simulated operations"
            />
          </div>
        </section>

        <section className="border-t border-border py-24">

          <Reveal>
            <SectionHeading
              title="Every layer. Connected."
              subtitle="One unified design language."
            />
          </Reveal>

          <div className="mt-12">
            <Card className="!p-8">

              <div
                className="flex flex-wrap items-center
                           justify-center gap-4"
              >
                {[
                  'Ingestion',
                  'Bronze',
                  'Silver',
                  'Gold',
                  'Marts',
                ].map((layer, index) => (
                  <div
                    key={layer}
                    className="flex items-center gap-4"
                  >
                    {index > 0 && (
                      <ArrowRight
                        size={18}
                        className="text-muted"
                      />
                    )}

                    <div
                      className="flex items-center gap-3
                                 rounded-lg border
                                 border-border px-5 py-4"
                    >
                      <Layers size={16} />
                      <span>{layer}</span>
                    </div>
                  </div>
                ))}
              </div>

            </Card>
          </div>

        </section>

        <section className="border-t border-border py-24">

          <Reveal>
            <SectionHeading
              title="Show, don't tell."
              subtitle="Seamlessly blended product illustrations."
            />
          </Reveal>

          <div className="mt-12 grid gap-4 md:grid-cols-2">

            <ProductShowcase
              caption="SQL workspace. Explore data directly."
            >
              <div
                className="mx-8 mt-12 h-[300px]
                           rounded-xl border border-border
                           bg-surface p-6"
              >
                <div className="flex items-center gap-2">
                  <Terminal size={17} />
                  <span>query.sql</span>
                </div>

                <div className="my-5 border-t border-border" />

                <pre
                  className="overflow-hidden text-sm
                             leading-8 text-muted"
                >
{`SELECT year_month,
       gross_sales
FROM mart_sales_monthly
ORDER BY year_month;`}
                </pre>
              </div>
            </ProductShowcase>

            <ProductShowcase
              caption="Data quality. Validated at every layer."
            >
              <div
                className="mx-8 mt-12 h-[300px]
                           rounded-xl border border-border
                           bg-surface p-6"
              >
                <h3 className="font-medium">
                  Validation results
                </h3>

                <div className="mt-5 space-y-5">
                  {[
                    ['dbt tests', '186 / 186'],
                    ['Export files', '84'],
                    ['Data comparisons', '1,224,054'],
                    ['KPI checks', '15 / 15'],
                  ].map(([label, value]) => (
                    <div
                      key={label}
                      className="flex items-center
                                 justify-between gap-3"
                    >
                      <div
                        className="flex items-center
                                   gap-3 text-muted"
                      >
                        <Check size={15} />
                        {label}
                      </div>

                      <span className="tabular-nums">
                        {value}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </ProductShowcase>

          </div>

        </section>

        <footer
          className="flex items-center justify-between
                     border-t border-border py-10"
        >
          <Wordmark className="!w-[110px]" />

          <span className="text-xs text-muted">
            NexusDW / Design foundation
          </span>
        </footer>

      </main>
    </div>
  )
}
