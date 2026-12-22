import type { APIRequestContext } from '@playwright/test'

// The account that backend/devtools creates in the end-to-end database on every start.
export const EMAIL = 'demo@example.com'
export const PASSWORD = 'only-for-end-to-end-tests'
export const SESSION_FILE = 'e2e-results/session.json'

/** The address of the sample repository that has data on every tab. */
export async function samplePath(request: APIRequestContext): Promise<string> {
  const repositories = await (await request.get('/api/repositories')).json()
  return `/repositories/${repositories.find((r: { source_type: string }) => r.source_type === 'github').id}`
}
