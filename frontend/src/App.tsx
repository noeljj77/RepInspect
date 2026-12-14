import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { createBrowserRouter, RouterProvider } from 'react-router'

import { routes } from './routes'

const queryClient = new QueryClient({
  defaultOptions: {
    // Switching back to a tab within half a minute shows what is already there. Changes made in
    // the app update or invalidate the cache themselves, so they always show at once.
    queries: { retry: 1, refetchOnWindowFocus: false, staleTime: 30_000 },
  },
})

const router = createBrowserRouter(routes)

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  )
}
