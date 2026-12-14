import { useSyncExternalStore } from 'react'
import { flushSync } from 'react-dom'

export type Theme = 'dark' | 'light'

const STORAGE_KEY = 'repinspect-theme'
const THEME_COLOR = { dark: '#0F131A', light: '#F3F5F8' }
const listeners = new Set<() => void>()

/** public/theme-init.js sets the attribute before the first paint, so it is the source of truth. */
const current = (): Theme => (document.documentElement.dataset.theme === 'light' ? 'light' : 'dark')

function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

function apply(theme: Theme) {
  document.documentElement.dataset.theme = theme
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', THEME_COLOR[theme])
  listeners.forEach((listener) => listener())
}

export function setTheme(theme: Theme) {
  try {
    localStorage.setItem(STORAGE_KEY, theme)
  } catch {
    // Storage can be blocked; the choice then lasts until the page is closed.
  }
  // The browser cross-fades two pictures of the page, which stays smooth however long the page is.
  const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  if (document.startViewTransition && !reduced) document.startViewTransition(() => flushSync(() => apply(theme)))
  else apply(theme)
}

export function useTheme(): { theme: Theme; setTheme: (theme: Theme) => void } {
  const theme = useSyncExternalStore(subscribe, current, () => 'dark' as Theme)
  return { theme, setTheme }
}
