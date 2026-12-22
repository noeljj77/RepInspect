import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { samplePath, SESSION_FILE } from './demo'

const SIZES = { phone: { width: 375, height: 812 }, desktop: { width: 1280, height: 800 } }
const THEMES = ['dark', 'light'] as const

/** Open a page and check what should hold for all of them. */
async function check(page: Page, path: string, name: string) {
  const errors: string[] = []
  page.on('pageerror', (error) => errors.push(error.message))
  page.on('console', (message) => {
    // Asking who is logged in answers 401 for a guest, which the browser reports as an error.
    if (message.type() === 'error' && !message.location().url.endsWith('/api/auth/me')) errors.push(message.text())
  })

  await page.goto(path)
  await page.waitForLoadState('networkidle')
  await expect(page.getByRole('heading').first()).toBeVisible()
  await expect(page.getByRole('status').filter({ hasText: /loading/i })).toHaveCount(0)
  await test.info().attach(name, { body: await page.screenshot({ fullPage: true }), contentType: 'image/png' })

  const { content, visible } = await page.evaluate(() => ({
    content: document.documentElement.scrollWidth,
    visible: document.documentElement.clientWidth,
  }))
  expect.soft(content, `${name} scrolls sideways`).toBeLessThanOrEqual(visible)

  const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze()
  const problems = violations.flatMap((v) => v.nodes.map((node) => `${v.id}: ${node.target.join(' ')} ${node.any[0]?.message ?? v.help}`))
  expect.soft(problems, `${name} has accessibility problems`).toEqual([])
  expect.soft(errors, `${name} logged errors`).toEqual([])
}

for (const [size, viewport] of Object.entries(SIZES)) {
  for (const theme of THEMES) {
    test.describe(`${size}, ${theme}`, () => {
      test.use({ viewport })
      test.beforeEach(({ page }) => page.addInitScript((t) => localStorage.setItem('repinspect-theme', t), theme))

      for (const path of ['/', '/login', '/register', '/no-such-page']) {
        test(`guest ${path}`, ({ page }) => check(page, path, path))
      }

      test.describe('logged in', () => {
        test.use({ storageState: SESSION_FILE })

        test('dashboard', ({ page }) => check(page, '/dashboard', 'dashboard'))

        for (const tab of ['', '/files', '/files?path=desk/reservations.py&line=32', '/dependencies', '/chat', '/interview', '/notes', '/history']) {
          test(`repository ${tab || '/overview'}`, async ({ page, request }) => {
            await check(page, (await samplePath(request)) + tab, tab || 'overview')
          })
        }

        test('a chat answer and an interview report', async ({ page, request }) => {
          const repository = await samplePath(request)
          const newest = async (kind: string) => (await (await request.get(`/api${repository}/${kind}`)).json())[0].id
          await check(page, `${repository}/chat?chat=${await newest('chats')}`, 'chat answer')
          await check(page, `${repository}/interview/mock/${await newest('mock-interviews')}`, 'report')
        })
      })
    })
  }
}
