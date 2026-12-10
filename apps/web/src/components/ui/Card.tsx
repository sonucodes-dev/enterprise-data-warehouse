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
