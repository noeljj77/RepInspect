import { expect, test } from '@playwright/test'

/** What a new visitor does, from creating an account to a graded interview. */
test('from a new account to a finished mock interview', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: 'Create an account' }).first().click()
  await page.getByLabel('Name').fill('New Visitor')
  await page.getByLabel('Email').fill(`visitor-${Date.now()}@example.com`)
  await page.getByLabel('Password').fill('a-password-for-this-test')
  await page.getByRole('button', { name: 'Create account' }).click()
  await expect(page).toHaveURL(/\/dashboard$/)

  await page.getByLabel('GitHub repository URL').fill('https://github.com/lending-desk-demo/lending-desk')
  await page.getByRole('button', { name: 'Analyze', exact: true }).click()
  const tabs = page.getByRole('navigation', { name: 'Repository sections' })
  await expect(tabs).toBeVisible()

  await tabs.getByRole('link', { name: 'Chat' }).click()
  await page.getByPlaceholder(/Ask/).fill('How are double bookings prevented?')
  await page.keyboard.press('Enter')
  await expect(page.getByText(/row is locked first/)).toBeVisible()

  // A citation opens the file at the quoted line.
  await page.getByRole('link', { name: /^Source 1: / }).first().click()
  await expect(page).toHaveURL(/\/files\?.*reservations\.py/)
  await expect(page.getByText('with_for_update()').first()).toBeVisible()

  await tabs.getByRole('link', { name: 'Interview' }).click()
  await page.getByRole('button', { name: 'Write 8 questions' }).click()
  await expect(page.getByRole('heading', { name: /How do you stop two people/ })).toBeVisible()

  await page.getByRole('combobox', { name: /^Questions/ }).selectOption('3')
  await page.getByRole('button', { name: /start/i }).click()
  await expect(page).toHaveURL(/\/interview\/mock\//)
  for (let question = 0; question < 3; question++) {
    await page.getByRole('textbox').fill('The tool is locked before the check.')
    await page.getByRole('button', { name: /submit|answer/i }).click()
    await expect(page.getByText('You explained the lock well.', { exact: false })).toHaveCount(question + 1)
  }
  await expect(page.getByText('75%').first()).toBeVisible()
})
