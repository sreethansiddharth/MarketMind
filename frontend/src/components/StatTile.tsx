import type { ReactNode } from 'react'
import { formatChange } from '../lib/format'

interface StatTileProps {
  label: ReactNode
  value: string | null
  changePct?: number | null
  footnote?: ReactNode
}

export function StatTile({ label, value, changePct, footnote }: StatTileProps) {
  const unavailable = value === null
  const change = formatChange(changePct)
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900">
      <div className="text-xs font-medium uppercase tracking-wide text-slate-600 dark:text-slate-400">
        {label}
      </div>
      {unavailable ? (
        <div className="mt-1 text-sm text-slate-600 dark:text-slate-400">
          Data unavailable right now
        </div>
      ) : (
        <>
          <div className="mt-1 text-xl font-semibold">{value}</div>
          {changePct !== undefined && (
            <div
              className="text-sm"
              aria-label={`${change.word} ${change.text} since the previous close`}
            >
              <span aria-hidden="true">
                {change.arrow} {change.text}
              </span>{' '}
              <span className="text-xs text-slate-600 dark:text-slate-400">
                {change.word} vs previous close
              </span>
            </div>
          )}
        </>
      )}
      {footnote && (
        <div className="mt-1 text-xs text-slate-600 dark:text-slate-400">{footnote}</div>
      )}
    </div>
  )
}
