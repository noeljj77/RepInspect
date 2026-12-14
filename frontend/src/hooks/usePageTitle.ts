import { useEffect } from 'react'

const APP = 'RepInspect'

/** Names the browser tab, so several open repositories can be told apart. */
export function usePageTitle(title?: string) {
  useEffect(() => {
    document.title = title ? `${title} · ${APP}` : APP
  }, [title])
}
