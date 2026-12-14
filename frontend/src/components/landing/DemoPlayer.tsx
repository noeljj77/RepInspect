import { Pause, Play } from 'lucide-react'
import { useState } from 'react'

import { buttonClass } from '../ui/button'

const STILL = '/how-it-works-still.png'

/** A recording of the real app. It starts as a still for people who ask their system to reduce motion. */
export default function DemoPlayer() {
  const [playing, setPlaying] = useState(() => !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches)

  return (
    <figure>
      <div className="overflow-hidden rounded-xl border border-line bg-surface">
        <img
          src={playing ? '/how-it-works.webp' : STILL}
          width={800}
          height={546}
          loading="lazy"
          decoding="async"
          alt="Recording of RepInspect: a GitHub link is analyzed, an overview and a chat answer quote the exact lines of code they rely on, and a mock interview answer is graded against the code."
          className="block h-auto w-full"
        />
      </div>
      <figcaption className="mt-2 flex items-center justify-between gap-4 text-sm text-muted">
        Recorded in the app with pallets/click, a public repository.
        <button type="button" onClick={() => setPlaying(!playing)} className={buttonClass('ghost', 'h-9 shrink-0 px-2')}>
          {playing ? <Pause size={14} aria-hidden="true" /> : <Play size={14} aria-hidden="true" />}
          {playing ? 'Pause' : 'Play'}
        </button>
      </figcaption>
    </figure>
  )
}
