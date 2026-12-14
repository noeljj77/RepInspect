import { render, screen } from '@testing-library/react'
import { createMemoryRouter, RouterProvider } from 'react-router'

import ErrorPage from './ErrorPage'

function crashWith(message: string) {
  vi.spyOn(console, 'error').mockImplementation(() => {})
  function Broken(): never {
    throw new Error(message)
  }
  const router = createMemoryRouter([{ path: '/', element: <Broken />, errorElement: <ErrorPage /> }])
  render(<RouterProvider router={router} />)
}

describe('ErrorPage', () => {
  it('offers a way out when a page crashes', async () => {
    crashWith('x is undefined')

    expect(await screen.findByRole('heading', { name: 'Something went wrong' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Reload the page' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Go to your library' })).toHaveAttribute('href', '/dashboard')
  })

  it('explains that the app was updated when a page can no longer be downloaded', async () => {
    crashWith('Failed to fetch dynamically imported module: /assets/ChatTab-abc.js')

    expect(await screen.findByRole('heading', { name: 'This page could not be downloaded' })).toBeInTheDocument()
  })
})
