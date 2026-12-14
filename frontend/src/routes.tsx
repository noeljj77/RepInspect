import type { RouteObject } from 'react-router'

import { GuestOnly, RequireAuth } from './components/auth/RouteGuards'
import AppLayout from './components/layout/AppLayout'
import { lazyElement } from './components/ui/lazyRoute'
import ErrorPage from './pages/ErrorPage'
import LandingPage from './pages/LandingPage'
import { loaders } from './pages/loaders'
import LoginPage from './pages/LoginPage'
import NotFoundPage from './pages/NotFoundPage'
import RegisterPage from './pages/RegisterPage'
import Root from './pages/Root'

// Kept separate from App so tests can mount the same routes in a memory router.
export const routes: RouteObject[] = [
  {
    element: <Root />,
    errorElement: <ErrorPage />,
    children: [
      { path: '/', element: <LandingPage /> },
      {
        element: <GuestOnly />,
        children: [
          { path: '/login', element: <LoginPage /> },
          { path: '/register', element: <RegisterPage /> },
        ],
      },
      {
        // Everything inside the app shell needs a logged-in user.
        element: <RequireAuth />,
        children: [
          {
            element: <AppLayout />,
            children: [
              { path: '/dashboard', element: lazyElement(loaders.dashboard) },
              {
                path: '/repositories/:repositoryId',
                element: lazyElement(loaders.repository),
                children: [
                  { index: true, element: lazyElement(loaders.overview) },
                  { path: 'files', element: lazyElement(loaders.files) },
                  { path: 'dependencies', element: lazyElement(loaders.dependencies) },
                  { path: 'chat', element: lazyElement(loaders.chat) },
                  { path: 'interview', element: lazyElement(loaders.interview) },
                  { path: 'interview/mock/:interviewId', element: lazyElement(loaders.mockInterview) },
                  { path: 'notes', element: lazyElement(loaders.notes) },
                  { path: 'history', element: lazyElement(loaders.history) },
                ],
              },
            ],
          },
        ],
      },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]
