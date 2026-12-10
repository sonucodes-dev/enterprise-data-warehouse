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
