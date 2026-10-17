const MAP = {
  up: {
    arrow: '▲',
    word: 'Up',
    cls: 'bg-emerald-50 text-emerald-900 border-emerald-300 dark:bg-emerald-950 dark:text-emerald-100',
  },
  down: {
    arrow: '▼',
    word: 'Down',
    cls: 'bg-rose-50 text-rose-900 border-rose-300 dark:bg-rose-950 dark:text-rose-100',
  },
  mixed: {
    arrow: '↔',
    word: 'Mixed',
    cls: 'bg-slate-100 text-slate-900 border-slate-300 dark:bg-slate-800 dark:text-slate-100',
  },
} as const

/** Direction is shown with an arrow AND a word, not colour alone. */
export function DirectionBadge({ direction }: { direction: 'up' | 'down' | 'mixed' }) {
  const m = MAP[direction]
  return (
    <span
      className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-xs font-medium ${m.cls}`}
    >
      <span aria-hidden="true">{m.arrow}</span>
      {m.word}
    </span>
  )
}
