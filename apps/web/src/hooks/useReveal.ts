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
