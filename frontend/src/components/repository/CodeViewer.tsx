import { memo, useEffect, useMemo, useRef, useState, type MouseEvent } from 'react'

import { cn } from '../../lib/cn'

/** Showing tens of thousands of lines at once makes the page sluggish, so start with a window. */
const INITIAL_LINES = 3000
const EXTRA_LINES_AFTER_TARGET = 200

interface Props {
  content: string
  /** 1-based line to highlight and scroll to. */
  highlightLine: number | null
  onSelectLine: (line: number) => void
}

/**
 * Memoised, so highlighting a line redraws two rows instead of thousands. Clicks are handled
 * once by the panel. The `code-line` class lets the browser skip rows that are off screen.
 */
const Line = memo(function Line({ number, text, highlighted }: { number: number; text: string; highlighted: boolean }) {
  return (
    <div
      data-highlighted={highlighted || undefined}
      className={cn(
        'code-line flex min-w-max border-l-2',
        highlighted ? 'border-mark bg-mark/[0.12]' : 'border-transparent',
      )}
    >
      <button
        type="button"
        data-line={number}
        aria-label={`Highlight line ${number}`}
        className={cn('w-14 shrink-0 pr-3 text-right select-none hover:text-ink', highlighted ? 'text-muted' : 'text-faint')}
      >
        {number}
      </button>
      <code className="pr-4 whitespace-pre">{text || ' '}</code>
    </div>
  )
})

export default function CodeViewer({ content, highlightLine, onSelectLine }: Props) {
  const lines = useMemo(() => content.split('\n'), [content])
  // A trailing newline would otherwise show up as an empty last line.
  const lineCount = lines.length > 1 && lines[lines.length - 1] === '' ? lines.length - 1 : lines.length

  const [showAll, setShowAll] = useState(false)
  const limit = showAll ? lineCount : Math.min(lineCount, Math.max(INITIAL_LINES, (highlightLine ?? 0) + EXTRA_LINES_AFTER_TARGET))
  const containerRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    // Scroll only inside the code panel. scrollIntoView would also scroll the whole page
    // and push the repository header and tabs out of sight.
    const container = containerRef.current
    const target = container?.querySelector<HTMLElement>('[data-highlighted]')
    if (!container || !target) return
    // A line that was just clicked is already in view: leave the code where it is.
    const top = target.offsetTop - container.scrollTop
    if (top >= 0 && top <= container.clientHeight - target.offsetHeight && container.scrollTop > 0) return
    container.scrollTop = Math.max(0, target.offsetTop - container.clientHeight / 2)
  }, [highlightLine, content])

  function onClick(event: MouseEvent) {
    const button = (event.target as Element).closest<HTMLElement>('[data-line]')
    if (button) onSelectLine(Number(button.dataset.line))
  }

  return (
    <div
      ref={containerRef}
      onClick={onClick}
      className="relative max-h-[70dvh] min-h-40 overflow-auto rounded-lg border border-line bg-canvas py-2 font-mono text-[13px] leading-6"
      role="region"
      aria-label="Source code"
      tabIndex={0}
    >
      {lines.slice(0, limit).map((text, index) => (
        <Line key={index} number={index + 1} text={text} highlighted={index + 1 === highlightLine} />
      ))}
      {limit < lineCount && (
        <button
          type="button"
          onClick={() => setShowAll(true)}
          className="mt-2 ml-14 text-sm text-muted underline underline-offset-4 hover:text-ink"
        >
          Show the remaining {(lineCount - limit).toLocaleString('en')} lines
        </button>
      )}
    </div>
  )
}
