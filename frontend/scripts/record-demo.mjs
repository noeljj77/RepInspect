/**
 * Records the "how it works" animation for the home page and the README from the running app.
 *
 *   python -m devtools.seed_demo     (in backend/, once)
 *   npm run record-demo              (with both development servers running, needs ffmpeg)
 *
 * It imports pallets/click into the demo account and asks the configured AI model real
 * questions, so it needs a Gemini key, uses about six requests and takes a few minutes.
 */
import { execFileSync } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { setTimeout as sleep } from 'node:timers/promises'

import { chromium } from '@playwright/test'

const APP = process.env.APP_URL ?? 'http://localhost:5173'
const REPOSITORY = 'https://github.com/pallets/click'
const QUESTION = 'How does Click turn a plain function into a command?'
const PAGE = { width: 1120, height: 700 }
const CAPTION_HEIGHT = 64
const OUTPUT = { width: 800, height: 546 }

const root = path.resolve(import.meta.dirname, '..', '..')
const [email, password] = readFileSync(path.join(root, 'backend/data/demo-login.txt'), 'utf8')
  .trim()
  .split(/\r?\n/)
  .map((line) => line.slice(line.indexOf(': ') + 2))

const browser = await chromium.launch()
const context = await browser.newContext({ baseURL: APP, viewport: PAGE, reducedMotion: 'reduce' })
const page = await context.newPage()
const shots = []

async function api(method, url, data) {
  const response = await context.request.fetch(`/api${url}`, { method, data })
  if (!response.ok()) throw new Error(`${method} ${url}: ${response.status()} ${await response.text()}`)
  return response.status() === 204 ? null : response.json()
}

/** Ask for something until `read` returns it. The free AI tier is often busy, so failures are retried. */
async function generate(what, start, read) {
  for (let attempt = 1; attempt <= 6; attempt++) {
    await start()
    for (;;) {
      const { status, value, error } = await read()
      if (status === 'completed' || status === 'ready') return value
      if (status === 'failed') {
        console.log(`${what}: ${error}`)
        break
      }
      await sleep(1000)
    }
    await sleep(attempt * 5000)
  }
  throw new Error(`${what} kept failing`)
}

async function shot(caption, seconds) {
  await page.evaluate(() => document.fonts.ready)
  await sleep(300)
  shots.push({ caption, seconds, image: await page.screenshot() })
  console.log(`${shots.length}. ${caption}`)
}

/** Scroll so that this element sits near the top, below the sticky header. */
const showNearTop = (locator, offset = 90) =>
  locator.evaluate((element, y) => window.scrollBy(0, element.getBoundingClientRect().top - y), offset)

await api('POST', '/auth/login', { email, password })
for (const old of await api('GET', '/repositories')) {
  if (old.source_url === REPOSITORY) await api('DELETE', `/repositories/${old.id}`)
}

// 1, 2: import
await page.goto('/dashboard')
await page.getByLabel('GitHub repository URL').fill(REPOSITORY)
await shot('Paste the link to a public GitHub repository', 2.6)
await page.getByRole('button', { name: 'Analyze', exact: true }).click()
await page.getByText('Downloading from GitHub').waitFor()
await shot('It reads and parses the files. Nothing is ever run', 2.4)

const id = new URL(page.url()).pathname.split('/')[2]
const base = `/repositories/${id}`
await generate('Import', async () => {}, async () => {
  const { latest_analysis: analysis } = await api('GET', base)
  return { status: analysis.status, error: analysis.error_message }
})

// 3: overview
await generate('Overview', () => api('POST', `${base}/ai/overview`), async () => {
  const overview = await api('GET', `${base}/ai/overview`)
  return { status: overview.status, error: overview.error_message }
})
await page.goto(base)
await page.getByRole('region', { name: 'How this project works' }).getByRole('link').first().waitFor()
await shot('Get an overview that quotes the code it is based on', 3)

// 4, 5: chat
await generate('Search index', async () => {}, async () => {
  const index = await api('GET', `${base}/index`)
  return { status: index.status, error: index.error_message }
})
await page.goto(`${base}/chat`)
await page.getByPlaceholder(/Ask/).fill(QUESTION)
await shot('Ask a question about how it is implemented', 2.4)
let chat
await generate(
  'Chat',
  async () => (chat = await api('POST', `${base}/chats`, { question: QUESTION })),
  async () => {
    const reply = (await api('GET', `${base}/chats/${chat.id}`)).messages[1]
    return { status: reply.status, error: reply.error_message }
  },
)
await page.goto(`${base}/chat?chat=${chat.id}`)
await page.getByRole('link', { name: /^Source 1: / }).first().waitFor()
await showNearTop(page.getByRole('heading', { name: QUESTION, level: 3 }))
await shot('Every answer cites the exact lines it relied on', 3.6)

// 6, 7, 8: mock interview
const questions = await generate('Questions', () => api('POST', `${base}/questions`, { count: 5 }), async () => {
  const { latest_batch: batch, questions } = await api('GET', `${base}/questions`)
  return { status: batch.status, error: batch.error_message, value: questions }
})
const interview = await api('POST', `${base}/mock-interviews`, { question_count: 3 })
const interviewUrl = `${base}/interview/mock/${interview.id}`
await page.goto(interviewUrl)
const box = page.getByRole('textbox', { name: /answer/i })
await box.waitFor()
await shot('Start a mock interview written from the code', 2.8)

const asked = questions.find((q) => q.question === interview.turns[0].prompt)
const answer = asked.answer_points.slice(0, 2).map((point) => point.statement).join(' ')
await box.fill(answer)
await shot('Answer out loud, in your own words', 2.4)

const turn = interview.turns[0].id
let sent = false
await generate(
  'Grading',
  () => {
    const path = sent ? `turns/${turn}/retry` : 'answer'
    const body = sent ? undefined : { answer }
    sent = true
    return api('POST', `${base}/mock-interviews/${interview.id}/${path}`, body)
  },
  async () => {
    const { turns } = await api('GET', `${base}/mock-interviews/${interview.id}`)
    const { status, error_message: error } = turns[0]
    return { status: status === 'graded' ? 'completed' : status, error }
  },
)
await page.goto(interviewUrl)
const checked = page.getByText('Your statements, checked against the code')
await checked.waitFor()
await showNearTop(checked, 260)
await shot('Each statement you make is checked against the code', 4)

// Put a caption under each picture, using the app's own fonts and colours.
await page.setViewportSize({ width: PAGE.width, height: PAGE.height + CAPTION_HEIGHT })
await page.goto('/')
const folder = mkdtempSync(path.join(tmpdir(), 'repinspect-recording-'))
const list = []
for (const [index, { caption, seconds, image }] of shots.entries()) {
  await page.evaluate(
    async ({ caption, index, count, src, height }) => {
      const dots = Array.from({ length: count }, (_, i) => {
        const [width, color] = i === index ? [26, 'mark'] : [9, i < index ? 'muted' : 'line']
        return `<i style="width:${width}px;height:9px;border-radius:9px;background:var(--color-${color})"></i>`
      }).join('')
      document.body.innerHTML = `<img src="${src}" style="display:block;width:100%">
        <div style="height:${height}px;display:flex;align-items:center;justify-content:space-between;padding:0 28px;
          border-top:1px solid var(--color-line);background:var(--color-raised);font-size:23px;font-weight:600">
          <span>${caption}</span><span style="display:flex;gap:7px">${dots}</span></div>`
      window.scrollTo(0, 0)
      await document.querySelector('img').decode()
    },
    {
      caption,
      index,
      count: shots.length,
      src: `data:image/png;base64,${image.toString('base64')}`,
      height: CAPTION_HEIGHT,
    },
  )
  const file = `frame-${index}.png`
  await page.screenshot({ path: path.join(folder, file) })
  list.push(`file '${file}'`, `duration ${seconds}`)
}
await browser.close()

// The last picture is listed twice because ffmpeg ignores the duration of the final entry.
writeFileSync(path.join(folder, 'frames.txt'), [...list, `file 'frame-${shots.length - 1}.png'`].join('\n'))
const size = `scale=${OUTPUT.width}:${OUTPUT.height}:flags=lanczos`
const total = shots.reduce((sum, { seconds }) => sum + seconds, 0)
const ffmpeg = (...args) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...args], { cwd: folder, stdio: 'inherit' })
const frames = ['-f', 'concat', '-i', 'frames.txt', '-t', String(total), '-fps_mode', 'vfr']
const asset = (name) => path.join(root, name)

ffmpeg(...frames, '-vf', size, '-c:v', 'libwebp_anim', '-quality', '80', '-loop', '0', asset('frontend/public/how-it-works.webp'))
ffmpeg(
  ...frames,
  '-vf',
  `${size},split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=none`,
  '-loop',
  '0',
  asset('docs/screenshots/how-it-works.gif'),
)
// The still is the chat answer: it shows best what the app is about.
ffmpeg('-i', 'frame-4.png', '-vf', `${size},split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=none`, '-update', '1', '-frames:v', '1', asset('frontend/public/how-it-works-still.png'))
rmSync(folder, { recursive: true })
console.log('Updated the recording for the home page and the README.')
