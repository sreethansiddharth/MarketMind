import { formatDateIST } from '../lib/format'

interface DataAgeProps {
  asOf: string | null | undefined
  delayMinutes?: number
  note?: string
  source?: string
}

/** Freshness label. Never implies real-time data. */
export function DataAge({ asOf, delayMinutes, note, source }: DataAgeProps) {
  if (!asOf) {
    return <p className="text-xs text-slate-600 dark:text-slate-400">Data unavailable right now.</p>
  }
  return (
    <p className="text-xs text-slate-600 dark:text-slate-400" title={note}>
      As of {formatDateIST(asOf)}
      {delayMinutes ? ` · delayed by at least ${delayMinutes} minutes` : ''}
      {source ? ` · source: ${source}` : ''}
    </p>
  )
}
