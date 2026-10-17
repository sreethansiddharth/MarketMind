import { useState } from 'react'
import type { History, HistoryStudy } from '../api/types'
import { formatDateIST, formatPct } from '../lib/format'
import { Term } from './Term'

export const LIMITS_SENTENCE = 'Past reactions do not predict future moves.'

function pctText(v: number | null): string {
  if (v === null) return 'n/a'
  return `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(2)}%`
}

function StudyRow({ s }: { s: HistoryStudy }) {
  const [open, setOpen] = useState(false)
  return (
    <>
      <tr className="border-b border-slate-100 align-top dark:border-slate-800">
        <td className="py-2 pr-3 font-medium">{s.label ?? s.target}</td>
        <td className="py-2 pr-3">
          <Term k="sample_size">n</Term> = {s.n_episodes}
        </td>
        {s.too_few ? (
          <td className="py-2 pr-3" colSpan={3}>
            Too few past episodes to say anything useful.
          </td>
        ) : (
          <>
            <td className="py-2 pr-3">{pctText(s.median_return_pct)}</td>
            <td className="py-2 pr-3">{formatPct(s.pct_positive, 0)} rose</td>
            <td className="py-2 pr-3">
              {pctText(s.min_return_pct)} to {pctText(s.max_return_pct)}
            </td>
          </>
        )}
        <td className="py-2">
          <button
            className="text-brand-600 underline dark:text-sky-400"
            onClick={() => setOpen((o) => !o)}
          >
            {open ? 'Hide' : 'Show'} dates
          </button>
        </td>
      </tr>
      {open && (
        <tr>
          <td colSpan={6} className="pb-3">
            <ul className="ml-4 list-disc text-xs text-slate-700 dark:text-slate-300">
              {s.episodes.map((e) => (
                <li key={e.event_date}>
                  {formatDateIST(e.event_date)}
                  {e.label ? ` (${e.label})` : ''}: measured {formatDateIST(e.start)} →{' '}
                  {formatDateIST(e.end)}, {pctText(e.return_pct)}
                </li>
              ))}
            </ul>
          </td>
        </tr>
      )}
    </>
  )
}

interface HistoricalPanelProps {
  history: History
  horizon: number
  onHorizonChange?: (h: number) => void
}

/** Past reactions with sample size, dates, range of outcomes and the limits sentence. */
export function HistoricalPanel({ history, horizon, onHorizonChange }: HistoricalPanelProps) {
  const studies = history.studies.filter((s) => s.horizon_days === horizon)
  return (
    <div>
      <div className="mb-2 flex flex-wrap items-center gap-2 text-sm">
        <span>What happened over the next</span>
        {[1, 5, 20].map((h) => (
          <button
            key={h}
            aria-pressed={h === horizon}
            onClick={() => onHorizonChange?.(h)}
            className={`rounded border px-2 py-0.5 ${
              h === horizon
                ? 'border-brand-600 bg-brand-50 font-semibold text-brand-900'
                : 'border-slate-300 dark:border-slate-600'
            }`}
          >
            {h} trading day{h > 1 ? 's' : ''}
          </button>
        ))}
      </div>
      {history.status === 'not_computed' || studies.length === 0 ? (
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Historical reactions have not been computed yet (they need stored price history). Nothing
          is estimated in the meantime.
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm" aria-label="Historical reactions">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase text-slate-600 dark:border-slate-700 dark:text-slate-400">
                <th className="py-1 pr-3">Market / sector</th>
                <th className="py-1 pr-3">Sample size</th>
                <th className="py-1 pr-3">Median move</th>
                <th className="py-1 pr-3">Share that rose</th>
                <th className="py-1 pr-3">Range of outcomes</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {studies.map((s) => (
                <StudyRow key={`${s.target}-${s.horizon_days}`} s={s} />
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="mt-2 text-xs text-slate-600 dark:text-slate-400">
        {history.method} Measured from the close of the first trading day after each event to avoid{' '}
        <Term k="lookahead_bias">lookahead bias</Term>. {history.note}
      </p>
      <p className="mt-1 text-sm font-medium">{LIMITS_SENTENCE}</p>
    </div>
  )
}
