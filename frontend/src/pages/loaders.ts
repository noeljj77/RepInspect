/** How to download each page inside the app shell. Vite makes a separate file for each one. */
export const loaders = {
  dashboard: () => import('./DashboardPage'),
  repository: () => import('./RepositoryPage'),
  overview: () => import('./repository/OverviewTab'),
  files: () => import('./repository/FilesTab'),
  dependencies: () => import('./repository/DependenciesTab'),
  chat: () => import('./repository/ChatTab'),
  interview: () => import('./repository/InterviewTab'),
  mockInterview: () => import('./repository/MockInterviewPage'),
  notes: () => import('./repository/NotesTab'),
  history: () => import('./repository/HistoryTab'),
}

/**
 * Fetch the rest of the app while the browser is idle, so opening a tab never waits for code.
 * The pages are small (about 35 kB together, compressed). Browsers without
 * requestIdleCallback simply load each page when it is first opened.
 */
export function preloadPages(): () => void {
  if (!('requestIdleCallback' in window)) return () => {}
  const id = window.requestIdleCallback(() => {
    // A failure here is harmless: the page is requested again when it is opened.
    for (const load of Object.values(loaders)) load().catch(() => {})
  })
  return () => window.cancelIdleCallback(id)
}
