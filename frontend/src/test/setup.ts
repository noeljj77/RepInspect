import '@testing-library/jest-dom/vitest'
import { configure } from '@testing-library/react'

// Pages are loaded on demand. On a busy machine the first import of one can take longer than
// the default wait of one second, which made tests fail at random.
configure({ asyncUtilTimeout: 10_000 })

// jsdom has no layout, so it does not implement scrolling.
window.scrollTo = () => {}

afterEach(() => {
  vi.unstubAllGlobals()
})
