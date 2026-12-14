import { useRouteError } from 'react-router'

import { buttonClass } from '../components/ui/button'
import { usePageTitle } from '../hooks/usePageTitle'

/** Browsers word this differently, but all of them mean a page's code could not be downloaded. */
const DOWNLOAD_FAILED = /dynamically imported module|importing a module script|preload css/i

/** Shown instead of a blank screen when a page crashes, or its code is gone after an update. */
export default function ErrorPage() {
  const error = useRouteError()
  const outdated = error instanceof Error && DOWNLOAD_FAILED.test(error.message)
  usePageTitle('Something went wrong')

  return (
    <main role="alert" className="mx-auto flex min-h-dvh max-w-md flex-col items-start justify-center px-4">
      <h1 className="text-3xl font-semibold">
        {outdated ? 'This page could not be downloaded' : 'Something went wrong'}
      </h1>
      <p className="mt-3 text-muted">
        {outdated
          ? 'RepInspect may have been updated, or your connection dropped. Reload to get the current version.'
          : 'The page ran into a problem it could not recover from. Nothing you saved is lost.'}
      </p>
      <div className="mt-6 flex gap-3">
        <button type="button" onClick={() => window.location.reload()} className={buttonClass('primary')}>
          Reload the page
        </button>
        <a href="/dashboard" className={buttonClass('secondary')}>
          Go to your library
        </a>
      </div>
    </main>
  )
}
