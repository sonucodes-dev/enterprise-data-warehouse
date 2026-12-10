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
