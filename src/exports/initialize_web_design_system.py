from pathlib import Path
from datetime import datetime
import json
import shutil

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "apps/web"
SRC = WEB / "src"

BACKUP = (
    ROOT / "data/processed/web_source_backups"
    / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
)

shutil.copytree(SRC, BACKUP / "src")

for name in ["package.json", "package-lock.json", "index.html"]:
    path = WEB / name
    if path.exists():
        shutil.copy2(path, BACKUP / name)

def write(relative, content):
    path = WEB / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")
    print(f"CREATED: {relative}")

print("=" * 80)
print("NEXUSDW GLOBAL DESIGN SYSTEM")
print("=" * 80)
print(f"Backup: {BACKUP}")

# ==========================================================
# 226 - CUSTOM TYPOGRAPHIC LOGO
# ==========================================================

write("src/components/ui/Wordmark.tsx", """
import type { SVGProps } from 'react'

type WordmarkProps = SVGProps<SVGSVGElement> & {
  compact?: boolean
}

export default function Wordmark({
  compact = false,
  className = '',
  ...props
}: WordmarkProps) {
  return (
    <svg
      viewBox={compact ? '0 0 62 58' : '0 0 362 58'}
      fill="currentColor"
      role="img"
      aria-label="NexusDW"
      className={`nexus-wordmark ${className}`}
      {...props}
    >
      <path d="M2 3H27L49 39V3H60V55H49L18 9H2ZM9 20H20V55H9Z" />

      {!compact && (
        <>
          <path d="M99 39H70V31H89C87 23 77 22 72 28L64 22C77 6 101 16 101 34V39ZM64 40H74C77 51 89 50 94 43L102 48C88 66 65 56 64 40Z" />
          <path d="M105 16H118L149 55H136ZM135 16H148L134 33L128 25ZM118 34L125 42L115 55H102Z" />
          <path d="M153 16H164V39Q164 50 175 46L187 46Q183 57 173 57Q153 57 153 39ZM177 16H188V38H177Z" />
          <path d="M194 32Q190 21 204 16Q220 11 229 24L219 29Q210 19 204 27L203 32ZM202 35H216Q231 35 230 46Q226 60 209 57Q197 56 191 46L201 41Q208 51 217 47Q222 43 215 43H202Z" />
          <path d="M237 3H257Q282 3 286 29H275Q271 14 257 14H237ZM237 22H248V44H257Q270 44 275 35H286Q282 55 257 55H237Z" />
          <path d="M289 3H301L313 36L326 3H336L343 23L337 37L331 20L317 55H306ZM348 3H360L342 55H330Z" />
        </>
      )}
    </svg>
  )
}
""")

write("public/favicon.svg", """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <style>
    rect { fill: #ffffff; }
    path { fill: #090909; }
    @media (prefers-color-scheme: dark) {
      rect { fill: #090909; }
      path { fill: #ffffff; }
    }
  </style>
  <rect width="64" height="64" rx="10"/>
  <path d="M8 10H27L44 39V10H54V54H44L21 18H8ZM12 25H22V54H12Z"/>
</svg>
""")

# ==========================================================
# 227 - TYPOGRAPHY
# ==========================================================

main_path = SRC / "main.tsx"

main = main_path.read_text(encoding="utf-8-sig")

font_imports = [
    "import '@fontsource-variable/geist'",
    "import '@fontsource-variable/jetbrains-mono'"
]

for font_import in font_imports:
    if font_import not in main:
        main = font_import + "\n" + main

main_path.write_text(main, encoding="utf-8")

print("CONFIGURED: Self-hosted typography")

# ==========================================================
# 228 - STRICT MONOCHROME DESIGN TOKENS
# ==========================================================

write("src/styles/tokens.css", """
:root {
  --font-ui: "Geist Variable", "Segoe UI", sans-serif;
  --font-code: "JetBrains Mono Variable", monospace;

  --radius-xs: 4px;
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 14px;
  --radius-xl: 20px;

  --duration-fast: 140ms;
  --duration-normal: 240ms;
  --duration-slow: 550ms;

  --ease-standard: cubic-bezier(0.2, 0, 0, 1);
  --ease-reveal: cubic-bezier(0.16, 1, 0.3, 1);

  --sidebar-width: 240px;
  --sidebar-collapsed-width: 64px;
  --navbar-height: 72px;
  --content-max-width: 1440px;
}

:root[data-theme="light"] {
  color-scheme: light;

  --background: #ffffff;
  --surface: #ffffff;
  --surface-secondary: #fafafa;
  --surface-hover: #f2f2f2;
  --surface-active: #eaeaea;

  --foreground: #111111;
  --text-secondary: #525252;
  --text-muted: #737373;

  --border: #e5e5e5;
  --border-strong: #cccccc;

  --action-background: #111111;
  --action-foreground: #ffffff;
  --action-hover: #303030;

  --focus-ring: #525252;
  --overlay: rgba(0, 0, 0, 0.35);

  --metric-positive: #15803d;
  --metric-negative: #b91c1c;
  --metric-warning: #a16207;

  --chart-primary: #2563eb;
  --chart-secondary: #0d9488;
  --chart-tertiary: #7c3aed;
  --chart-positive: #15803d;
  --chart-negative: #dc2626;
  --chart-warning: #ca8a04;
  --chart-neutral: #737373;
  --chart-grid: #e5e5e5;
}

:root[data-theme="dark"],
:root:not([data-theme]) {
  color-scheme: dark;

  --background: #090909;
  --surface: #111111;
  --surface-secondary: #151515;
  --surface-hover: #1c1c1c;
  --surface-active: #262626;

  --foreground: #fafafa;
  --text-secondary: #a3a3a3;
  --text-muted: #929292;

  --border: #292929;
  --border-strong: #404040;

  --action-background: #fafafa;
  --action-foreground: #090909;
  --action-hover: #d4d4d4;

  --focus-ring: #a3a3a3;
  --overlay: rgba(0, 0, 0, 0.65);

  --metric-positive: #4ade80;
  --metric-negative: #f87171;
  --metric-warning: #fbbf24;

  --chart-primary: #60a5fa;
  --chart-secondary: #2dd4bf;
  --chart-tertiary: #a78bfa;
  --chart-positive: #4ade80;
  --chart-negative: #f87171;
  --chart-warning: #fbbf24;
  --chart-neutral: #a3a3a3;
  --chart-grid: #292929;
}
""")

# ==========================================================
# 229 - PERSISTENT THEME ENGINE
# ==========================================================

write("src/lib/theme.ts", """
export type Theme = 'light' | 'dark'

const STORAGE_KEY = 'nexusdw-theme'

export function getTheme(): Theme {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)

    if (stored === 'light' || stored === 'dark') {
      return stored
    }
  } catch {
    // Storage can be unavailable in private environments.
  }

  return 'dark'
}

export function applyTheme(theme: Theme): void {
  document.documentElement.dataset.theme = theme
  document.documentElement.style.colorScheme = theme

  document.querySelector('meta[name="theme-color"]')
    ?.setAttribute(
      'content',
      theme === 'dark' ? '#090909' : '#ffffff'
    )

  try {
    localStorage.setItem(STORAGE_KEY, theme)
  } catch {
    // Theme switching still works without persistence.
  }

  window.dispatchEvent(
    new CustomEvent('nexusdw-theme-change', {
      detail: theme,
    })
  )
}

export function toggleTheme(): void {
  const current = document.documentElement.dataset.theme

  applyTheme(current === 'dark' ? 'light' : 'dark')
}
""")

write("src/hooks/useTheme.ts", """
import { useSyncExternalStore } from 'react'
import {
  getTheme,
  applyTheme,
  toggleTheme,
} from '../lib/theme'

function subscribe(callback: () => void) {
  window.addEventListener(
    'nexusdw-theme-change',
    callback
  )

  window.addEventListener('storage', callback)

  return () => {
    window.removeEventListener(
      'nexusdw-theme-change',
      callback
    )
    window.removeEventListener('storage', callback)
  }
}

export function useTheme() {
  const theme = useSyncExternalStore(
    subscribe,
    getTheme,
    () => 'dark'
  )

  return {
    theme,
    setTheme: applyTheme,
    toggleTheme,
  }
}
""")

# Apply theme before first paint.

html_path = WEB / "index.html"
html = html_path.read_text(encoding="utf-8-sig")

theme_script = """
<script id="nexusdw-theme-init">
  (function () {
    var theme = "dark";
    try {
      var stored = localStorage.getItem("nexusdw-theme");
      if (stored === "light" || stored === "dark") {
        theme = stored;
      }
    } catch (_) {}
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme;
  })();
</script>
"""

if 'id="nexusdw-theme-init"' not in html:
    html = html.replace("</head>", theme_script + "</head>")

html_path.write_text(html, encoding="utf-8")

print("CONFIGURED: Pre-paint theme initialization")

# ==========================================================
# 230 - REUSABLE UI COMPONENTS
# ==========================================================

write("src/components/ui/Button.tsx", """
import type { ButtonHTMLAttributes } from 'react'
import clsx from 'clsx'

interface ButtonProps
  extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost'
  size?: 'sm' | 'md' | 'lg'
}

export default function Button({
  variant = 'primary',
  size = 'md',
  className,
  type = 'button',
  children,
  ...props
}: ButtonProps) {
  return (
    <button
      type={type}
      className={clsx(
        'ui-button',
        `ui-button--${variant}`,
        `ui-button--${size}`,
        className,
      )}
      {...props}
    >
      {children}
    </button>
  )
}
""")

write("src/components/ui/ThemeToggle.tsx", """
import { Sun, Moon } from 'lucide-react'
import { useTheme } from '../../hooks/useTheme'
import Button from './Button'

export default function ThemeToggle() {
  const { theme, toggleTheme } = useTheme()

  const label = theme === 'dark'
    ? 'Switch to light mode'
    : 'Switch to dark mode'

  return (
    <Button
      variant="ghost"
      size="sm"
      onClick={toggleTheme}
      aria-label={label}
      title={label}
    >
      {theme === 'dark'
        ? <Sun size={18} />
        : <Moon size={18} />}
    </Button>
  )
}
""")

write("src/components/ui/Card.tsx", """
import type { HTMLAttributes } from 'react'
import clsx from 'clsx'

export default function Card({
  children,
  className,
  ...props
}: HTMLAttributes<HTMLElement>) {
  return (
    <section
      className={clsx('ui-card', className)}
      {...props}
    >
      {children}
    </section>
  )
}
""")

write("src/components/ui/MetricCard.tsx", """
import Card from './Card'

export type MetricCondition =
  | 'neutral'
  | 'positive'
  | 'negative'
  | 'warning'

interface MetricCardProps {
  label: string
  value: string
  condition?: MetricCondition
  detail?: string
}

export default function MetricCard({
  label,
  value,
  condition = 'neutral',
  detail,
}: MetricCardProps) {
  return (
    <Card className="metric-card">
      <span className="metric-label">
        {label}
      </span>

      <strong
        className={
          `metric-value metric-value--${condition}`
        }
      >
        {value}
      </strong>

      {detail && (
        <span className="metric-detail">
          {detail}
        </span>
      )}
    </Card>
  )
}
""")

write("src/components/ui/SectionHeading.tsx", """
interface SectionHeadingProps {
  title: string
  subtitle?: string
  centered?: boolean
}

export default function SectionHeading({
  title,
  subtitle,
  centered = false,
}: SectionHeadingProps) {
  return (
    <header className={
      `section-heading ${centered ? 'is-centered' : ''}`
    }>
      <h2>{title}</h2>
      {subtitle && <p>{subtitle}</p>}
    </header>
  )
}
""")

# ==========================================================
# SCROLL REVEAL AND REDUCED-MOTION SUPPORT
# ==========================================================

write("src/hooks/useReveal.ts", """
import { useEffect, useRef } from 'react'

export function useReveal<T extends HTMLElement>() {
  const ref = useRef<T>(null)

  useEffect(() => {
    const element = ref.current

    if (!element) return

    if (
      window.matchMedia(
        '(prefers-reduced-motion: reduce)'
      ).matches ||
      !('IntersectionObserver' in window)
    ) {
      element.dataset.revealed = 'true'
      return
    }

    element.dataset.revealReady = 'true'

    const observer = new IntersectionObserver(
      entries => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            element.dataset.revealed = 'true'
            observer.unobserve(element)
          }
        }
      },
      {
        threshold: 0.12,
        rootMargin: '0px 0px -30px 0px',
      }
    )

    observer.observe(element)

    return () => observer.disconnect()
  }, [])

  return ref
}
""")

write("src/components/ui/Reveal.tsx", """
import type { ReactNode, CSSProperties } from 'react'
import { useReveal } from '../../hooks/useReveal'

interface RevealProps {
  children: ReactNode
  className?: string
  delay?: number
}

export default function Reveal({
  children,
  className = '',
  delay = 0,
}: RevealProps) {
  const ref = useReveal<HTMLDivElement>()

  return (
    <div
      ref={ref}
      className={`reveal ${className}`}
      style={{
        '--reveal-delay': `${delay}ms`,
      } as CSSProperties}
    >
      {children}
    </div>
  )
}
""")

# ==========================================================
# SEAMLESS PRODUCT SHOWCASE COMPONENT
# ==========================================================

write("src/components/ui/ProductShowcase.tsx", """
import type { ReactNode } from 'react'

interface ProductShowcaseProps {
  children: ReactNode
  caption?: string
  className?: string
}

export default function ProductShowcase({
  children,
  caption,
  className = '',
}: ProductShowcaseProps) {
  return (
    <figure
      className={`product-showcase ${className}`}
    >
      <div className="showcase-illustration">
        {children}
      </div>

      {caption && (
        <figcaption>{caption}</figcaption>
      )}
    </figure>
  )
}
""")

# ==========================================================
# REUSABLE ANIMATION SYSTEM
# ==========================================================

write("src/styles/motion.css", """
@keyframes enter-up {
  from {
    opacity: 0;
    transform: translateY(16px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes soft-appear {
  from { opacity: 0; }
  to { opacity: 1; }
}

@keyframes flow-travel {
  from { stroke-dashoffset: 30; }
  to { stroke-dashoffset: 0; }
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.animate-enter {
  animation:
    enter-up 700ms var(--ease-reveal) both;
}

.animate-appear {
  animation:
    soft-appear 450ms var(--ease-standard) both;
}

.reveal[data-reveal-ready="true"] {
  opacity: 0;
  transform: translateY(22px);

  transition:
    opacity 750ms var(--ease-reveal),
    transform 750ms var(--ease-reveal);

  transition-delay: var(--reveal-delay, 0ms);
}

.reveal[data-revealed="true"] {
  opacity: 1;
  transform: translateY(0);
}

.flow-path {
  stroke-dasharray: 5 10;
  animation: flow-travel 1.4s linear infinite;
}

@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }

  .reveal {
    opacity: 1 !important;
    transform: none !important;
  }

  .flow-path {
    animation: none;
  }
}
""")

# ==========================================================
# GLOBAL DESIGN SYSTEM STYLESHEET
# ==========================================================

write("src/styles/index.css", """
@import "tailwindcss";
@import "./tokens.css";
@import "./motion.css";

@theme {
  --font-sans: "Geist Variable", "Segoe UI", sans-serif;
  --font-mono: "JetBrains Mono Variable", monospace;
}

@theme inline {
  --color-background: var(--background);
  --color-foreground: var(--foreground);
  --color-surface: var(--surface);
  --color-border: var(--border);
  --color-muted: var(--text-muted);
}

* {
  box-sizing: border-box;
}

html {
  scroll-behavior: smooth;
  scroll-padding-top: var(--navbar-height);
}

body {
  margin: 0;
  min-width: 320px;
  min-height: 100vh;

  font-family: var(--font-ui);
  font-size: 14px;
  line-height: 1.5;

  color: var(--foreground);
  background: var(--background);

  font-synthesis: none;
  text-rendering: optimizeLegibility;
  -webkit-font-smoothing: antialiased;

  transition:
    background-color var(--duration-normal),
    color var(--duration-normal);
}

button,
input,
select,
textarea {
  font: inherit;
  color: inherit;
}

button:not(:disabled) {
  cursor: pointer;
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.45;
}

button:focus-visible,
a:focus-visible,
input:focus-visible,
select:focus-visible,
textarea:focus-visible {
  outline: 2px solid var(--focus-ring);
  outline-offset: 3px;
}

a {
  color: inherit;
  text-decoration: none;
}

code,
pre,
kbd {
  font-family: var(--font-code);
}

::selection {
  background: var(--foreground);
  color: var(--background);
}

::-webkit-scrollbar {
  width: 7px;
  height: 7px;
}

::-webkit-scrollbar-thumb {
  background: var(--border-strong);
  border-radius: 8px;
}

::-webkit-scrollbar-track {
  background: var(--background);
}

.nexus-wordmark {
  width: 136px;
  height: auto;
  display: block;
  color: var(--foreground);
}

.ui-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;

  font-weight: 500;
  white-space: nowrap;

  border: 1px solid transparent;
  border-radius: 999px;

  transition:
    background-color var(--duration-fast),
    border-color var(--duration-fast),
    transform var(--duration-fast);
}

.ui-button:active:not(:disabled) {
  transform: scale(0.97);
}

.ui-button--sm {
  padding: 8px 12px;
  font-size: 12px;
}

.ui-button--md {
  padding: 10px 18px;
  font-size: 13px;
}

.ui-button--lg {
  padding: 13px 22px;
  font-size: 14px;
}

.ui-button--primary {
  background: var(--action-background);
  color: var(--action-foreground);
}

.ui-button--primary:hover:not(:disabled) {
  background: var(--action-hover);
}

.ui-button--secondary {
  background: var(--surface);
  border-color: var(--border);
}

.ui-button--secondary:hover:not(:disabled),
.ui-button--ghost:hover:not(:disabled) {
  background: var(--surface-hover);
}

.ui-button--ghost {
  background: transparent;
  color: var(--text-secondary);
}

.ui-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 22px;
}

.metric-card {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 12px;
}

.metric-label {
  color: var(--text-secondary);
  font-size: 13px;
}

.metric-value {
  font-size: clamp(24px, 2.5vw, 34px);
  font-weight: 600;
  line-height: 1.15;
  letter-spacing: -0.055em;
  font-variant-numeric: tabular-nums;
}

.metric-value--neutral {
  color: var(--foreground);
}

.metric-value--positive {
  color: var(--metric-positive);
}

.metric-value--negative {
  color: var(--metric-negative);
}

.metric-value--warning {
  color: var(--metric-warning);
}

.metric-detail {
  color: var(--text-muted);
  font-size: 12px;
}

.section-heading h2,
.section-heading p {
  margin: 0;

  font-size: clamp(26px, 4vw, 44px);
  font-weight: 550;
  letter-spacing: -0.045em;
  line-height: 1.18;
}

.section-heading p {
  color: var(--text-secondary);
}

.section-heading.is-centered {
  text-align: center;
}

.product-showcase {
  position: relative;
  overflow: hidden;

  border: 1px solid var(--border);
  border-radius: var(--radius-lg);

  background: var(--background);
  margin: 0;
}

.showcase-illustration {
  position: relative;
  overflow: hidden;

  mask-image: linear-gradient(
    to bottom,
    #000000 0%,
    #000000 42%,
    transparent 100%
  );

  -webkit-mask-image: linear-gradient(
    to bottom,
    #000000 0%,
    #000000 42%,
    transparent 100%
  );
}

.product-showcase figcaption {
  padding: 24px;
  color: var(--text-secondary);
  font-size: 14px;
}

.content-container {
  width: min(
    calc(100% - 64px),
    var(--content-max-width)
  );

  margin-inline: auto;
}

@media (max-width: 640px) {
  .content-container {
    width: calc(100% - 32px);
  }

  .ui-card {
    padding: 16px;
  }
}
""")

# ==========================================================
# DESIGN SYSTEM PREVIEW
# This is temporary, not the final landing page.
# ==========================================================

write("src/pages/DesignPreview.tsx", """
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
""")

# Preserve the original technical foundation.
# Temporarily mount the design system preview.

app_path = SRC / "App.tsx"

foundation_path = SRC / "pages/FoundationPreview.tsx"

if not foundation_path.exists():
    original = app_path.read_text(encoding="utf-8-sig")
    original = original.replace(
        "'./lib/data'", "'../lib/data'"
    )
    original = original.replace(
        "'./types/catalog'", "'../types/catalog'"
    )

    foundation_path.write_text(
        original, encoding="utf-8"
    )

write("src/App.tsx", """
import DesignPreview from './pages/DesignPreview'

export default function App() {
  return <DesignPreview />
}
""")

# ==========================================================
# DESIGN SYSTEM AUDIT
# ==========================================================

summary = {
    "project": "NexusDW",
    "steps": "226-230",
    "design_version": "1.0.0",
    "design_language": "Premium monochrome",
    "themes": ["light", "dark"],
    "default_theme": "dark",
    "logo": "Custom typographic SVG approximation",
    "primary_font": "Geist Variable",
    "code_font": "JetBrains Mono Variable",
    "semantic_color_policy": {
        "backgrounds": "monochrome only",
        "cards": "monochrome only",
        "buttons": "monochrome only",
        "navigation": "monochrome only",
        "charts": "semantic colors allowed",
        "metric_values": "condition-based colors allowed"
    },
    "theme_persistence": True,
    "reduced_motion_support": True,
    "scroll_reveal": True,
    "product_showcase_masking": True,
    "backup": str(BACKUP),
    "final_landing_page_implemented": False,
    "workspace_implemented": False
}

summary_path = ROOT / "reports/web_design_system.json"

summary_path.write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("=" * 80)
print("NEXUSDW DESIGN SYSTEM GENERATED")
print("=" * 80)
print("Custom SVG typography logo: CREATED")
print("Monochrome design tokens: CREATED")
print("Persistent dual theme: CREATED")
print("Reusable UI components: CREATED")
print("Scroll reveal system: CREATED")
print("Blended product showcases: CREATED")
print("Reduced-motion accessibility: CREATED")
print("Original frontend foundation: PRESERVED")
print("Public analytical datasets: UNCHANGED")
print("=" * 80)
