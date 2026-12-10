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
