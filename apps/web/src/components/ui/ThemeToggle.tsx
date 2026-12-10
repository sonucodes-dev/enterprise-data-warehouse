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
