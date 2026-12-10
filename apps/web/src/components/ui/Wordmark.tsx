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
