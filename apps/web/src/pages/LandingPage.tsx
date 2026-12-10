import type { ReactNode } from 'react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight, ArrowUpRight, CodeXml, Menu, X,
} from 'lucide-react'

import Wordmark from '../components/ui/Wordmark'
import ThemeToggle from '../components/ui/ThemeToggle'
import Reveal from '../components/ui/Reveal'
import { useWarehouseData } from '../hooks/useWarehouseData'

import {
  DashboardPreview,
  ArchitectureFlow,
  SourceIllustration,
  ModelIllustration,
  MartsIllustration,
  SQLIllustration,
  ExplorerIllustration,
  QualityIllustration,
  BenchmarkIllustration,
  PipelineIllustration,
  ReplayIllustration,
} from '../components/landing/Illustrations'

const REPO = 'https://github.com/Jixu-Dev'

function Heading({
  title, subtitle,
}: { title: string; subtitle: string }) {
  return (
    <Reveal className="landing-section-heading">
      <h2>{title}</h2>
      <p>{subtitle}</p>
    </Reveal>
  )
}

function Showcase({
  children, title, description, to,
}: {
  children: ReactNode
  title: string
  description: string
  to: string
}) {
  return (
    <Link className="joined-panel" to={to}>
      <div className="joined-art">{children}</div>

      <div className="joined-caption">
        <p>
          <strong>{title}.</strong> {description}
        </p>
        <span className="circle-arrow">
          <ArrowRight size={16} />
        </span>
      </div>
    </Link>
  )
}

export default function LandingPage() {
  const data = useWarehouseData()
  const [menuOpen, setMenuOpen] = useState(false)

  return (
    <div className="landing-page">

      <header className="landing-navbar">
        <div className="landing-nav-inner">
          <Link to="/" aria-label="NexusDW home">
            <Wordmark />
          </Link>

          <nav className={`landing-nav-links ${menuOpen ? 'open' : ''}`}>
            <a href="#product" onClick={() => setMenuOpen(false)}>Product</a>
            <a href="#architecture" onClick={() => setMenuOpen(false)}>Architecture</a>
            <a href="#engineering" onClick={() => setMenuOpen(false)}>Engineering</a>
          </nav>

          <div className="landing-nav-actions">
            <ThemeToggle />

            <a
              href={REPO}
              target="_blank"
              rel="noreferrer"
              aria-label="GitHub profile"
              className="github-link"
            >
              <CodeXml size={19} />
            </a>

            <Link className="landing-button small" to="/workspace">
              Workspace <ArrowUpRight size={14} />
            </Link>

            <button
              className="mobile-menu-button"
              aria-label="Toggle navigation"
              aria-expanded={menuOpen}
              onClick={() => setMenuOpen(!menuOpen)}
            >
              {menuOpen ? <X size={20} /> : <Menu size={20} />}
            </button>
          </div>
        </div>
      </header>

      <main>

        {/* 01 â€” HERO */}

        <section className="landing-hero" id="product">

          <div className="hero-copy animate-enter">
            <h1>
              From raw data to
              <br />
              <span>enterprise intelligence.</span>
            </h1>

            <p>
              One platform. Every layer of data.
            </p>

            <Link className="landing-button" to="/workspace">
              Launch workspace <ArrowUpRight size={17} />
            </Link>
          </div>

          {/* 02 â€” MAIN PRODUCT SHOWCASE */}

          <div className="hero-showcase animate-enter">
            <div className="hero-product-mask">
              <DashboardPreview
                metric={data.metric}
                sales={data.sales}
                logistics={data.logistics}
              />
            </div>

            {data.error && (
              <p role="alert" className="landing-data-error">
                Analytical data could not be loaded.
              </p>
            )}
          </div>

        </section>

        {/* 03 â€” TECHNOLOGY STRIP */}

        <section className="technology-section landing-container">
          <Reveal>
            <p className="eyebrow">BUILT WITH</p>

            <div className="technology-strip">
              {[
                'Python',
                'PostgreSQL',
                'dbt',
                'Power BI',
                'DuckDB',
                'React',
              ].map(name => (
                <span key={name}>{name}</span>
              ))}
            </div>
          </Reveal>
        </section>

        {/* 04 â€” ARCHITECTURE */}

        <section id="architecture" className="landing-section landing-container">

          <Heading
            title="Built on a unified foundation."
            subtitle="Every layer. Connected."
          />

          <Reveal>
            <ArchitectureFlow />
          </Reveal>

          <Reveal>
            <div className="joined-grid three">
              <Showcase
                title="Sources"
                description="Historical retail and simulated operations."
                to="/workspace/architecture"
              >
                <SourceIllustration />
              </Showcase>

              <Showcase
                title="Warehouse"
                description="Structured and validated business data."
                to="/workspace/architecture"
              >
                <ModelIllustration />
              </Showcase>

              <Showcase
                title="Analytics marts"
                description="Business-ready intelligence."
                to="/workspace/analytics"
              >
                <MartsIllustration />
              </Showcase>
            </div>
          </Reveal>

        </section>

        {/* 05 â€” ANALYTICS WORKSPACE */}

        <section className="landing-section landing-container">

          <Heading
            title="Your data. Your questions."
            subtitle="Explore, query, and understand."
          />

          <Reveal>
            <div className="joined-grid two">
              <Showcase
                title="SQL workspace"
                description="Explore data through analytical queries."
                to="/workspace/sql"
              >
                <SQLIllustration rows={data.sales} />
              </Showcase>

              <Showcase
                title="Data explorer"
                description="Discover every published dataset."
                to="/workspace/explorer"
              >
                <ExplorerIllustration catalog={data.catalog} />
              </Showcase>
            </div>
          </Reveal>

        </section>

        {/* 06 â€” QUALITY AND PERFORMANCE */}

        <section id="engineering" className="landing-section landing-container">

          <Heading
            title="Trust every result."
            subtitle="Validated. Measured. Optimized."
          />

          <Reveal>
            <div className="joined-grid two">
              <Showcase
                title="Data quality"
                description="Validation at every warehouse layer."
                to="/workspace/quality"
              >
                <QualityIllustration />
              </Showcase>

              <Showcase
                title="Performance"
                description="Measured SQL optimization."
                to="/workspace/performance"
              >
                <BenchmarkIllustration />
              </Showcase>
            </div>
          </Reveal>

        </section>

        {/* 07 â€” PIPELINE AND REPLAY */}

        <section className="landing-section landing-container">

          <Heading
            title="Follow every transformation."
            subtitle="From ingestion to intelligence."
          />

          <Reveal>
            <div className="joined-grid two">
              <Showcase
                title="Pipelines"
                description="Understand how data moves."
                to="/workspace/pipelines"
              >
                <PipelineIllustration />
              </Showcase>

              <Showcase
                title="Historical replay"
                description="Explore how data changes over time."
                to="/workspace/replay"
              >
                <ReplayIllustration />
              </Showcase>
            </div>
          </Reveal>

        </section>

        {/* 08 â€” FINAL CALL TO ACTION */}

        <section className="landing-final">
          <Reveal>
            <h2>Intelligence starts here.</h2>
            <Link className="landing-button" to="/workspace">
              Explore NexusDW <ArrowUpRight size={17} />
            </Link>
          </Reveal>
        </section>

      </main>

      <footer className="landing-footer landing-container">
        <Wordmark />
        <span>Enterprise Data Warehouse</span>
        <a href={REPO} target="_blank" rel="noreferrer">
          GitHub <ArrowUpRight size={14} />
        </a>
      </footer>

    </div>
  )
}

