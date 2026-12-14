import { Outlet, ScrollRestoration } from 'react-router'

/** Wraps every page: new pages start at the top, and Back returns to where you were. */
export default function Root() {
  return (
    <>
      <Outlet />
      <ScrollRestoration />
    </>
  )
}
