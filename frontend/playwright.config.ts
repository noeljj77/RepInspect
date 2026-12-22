import { existsSync } from 'node:fs'
import path from 'node:path'

import { defineConfig, devices } from '@playwright/test'

// Ports of their own, so the tests can run while the development servers are up.
const API_PORT = 8010
const WEB_PORT = 4180

const backend = path.resolve('..', 'backend')
const venvPython = [path.join(backend, '.venv', 'Scripts', 'python.exe'), path.join(backend, '.venv', 'bin', 'python')]
const python = venvPython.find((file) => existsSync(file)) ?? 'python'

export default defineConfig({
  testDir: './e2e',
  outputDir: './e2e-results',
  // The tests share one account and one small server.
  workers: 4,
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  // The report has a screenshot of every page: npx playwright show-report
  reporter: [[process.env.CI ? 'github' : 'list'], ['html', { open: 'never' }]],
  use: {
    baseURL: `http://localhost:${WEB_PORT}`,
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    // Pages should not be caught halfway through an animation.
    contextOptions: { reducedMotion: 'reduce' },
  },
  projects: [
    { name: 'login', testMatch: 'login.setup.ts' },
    { name: 'app', testMatch: '*.spec.ts', dependencies: ['login'], use: devices['Desktop Chrome'] },
  ],
  webServer: [
    {
      command: `"${python}" -m devtools.e2e_server`,
      cwd: backend,
      env: { E2E_API_PORT: String(API_PORT) },
      url: `http://localhost:${API_PORT}/api/health`,
      timeout: 120_000,
    },
    {
      // The production build, because that is what people get.
      command: `npm run build && npm run preview -- --port ${WEB_PORT} --strictPort`,
      env: { API_PROXY_TARGET: `http://localhost:${API_PORT}` },
      url: `http://localhost:${WEB_PORT}`,
      timeout: 120_000,
    },
  ],
})
