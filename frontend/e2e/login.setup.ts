import { expect, test } from '@playwright/test'

import { EMAIL, PASSWORD, SESSION_FILE } from './demo'

test('a wrong password is refused, the right one opens the library', async ({ page }) => {
  await page.goto('/dashboard')
  await expect(page).toHaveURL(/\/login$/)

  await page.getByLabel('Email').fill(EMAIL)
  await page.getByLabel('Password').fill('not-the-password')
  await page.getByRole('button', { name: 'Log in' }).click()
  await expect(page.getByRole('alert')).toHaveText('Incorrect email or password')

  await page.getByLabel('Password').fill(PASSWORD)
  await page.getByRole('button', { name: 'Log in' }).click()
  await expect(page).toHaveURL(/\/dashboard$/)
  await expect(page.getByRole('main').getByText('lending-desk-web')).toBeVisible()

  await page.context().storageState({ path: SESSION_FILE })
})
