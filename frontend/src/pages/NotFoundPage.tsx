import { Link } from 'react-router'

import { buttonClass } from '../components/ui/button'
import { usePageTitle } from '../hooks/usePageTitle'

export default function NotFoundPage() {
  usePageTitle('Page not found')
  return (
    <main className="mx-auto flex min-h-dvh max-w-md flex-col items-start justify-center px-4">
      <h1 className="text-3xl font-semibold tracking-tight">Page not found</h1>
      <p className="mt-3 text-muted">This address doesn't match any page. Check the link or start from the home page.</p>
      <Link to="/" className={buttonClass('secondary', 'mt-6')}>
        Go to home page
      </Link>
    </main>
  )
}
