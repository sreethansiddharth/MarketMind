import type { ReactNode } from 'react'
import type { AsyncState } from '../api/client'
import { WarningBanner } from './WarningBanner'

interface AsyncViewProps<T> {
  state: AsyncState<T>
  children: (data: T) => ReactNode
  empty?: (data: T) => boolean
  emptyMessage?: string
  what?: string
}

/** Loading, error and empty states for every data view: never a blank space. */
export function AsyncView<T>({
  state,
  children,
  empty,
  emptyMessage,
  what = 'data',
}: AsyncViewProps<T>) {
  const { data, error, loading, reload } = state
  if (loading && !data) {
    return (
      <p role="status" className="animate-pulse text-sm text-slate-600 dark:text-slate-400">
        Loading {what}…
      </p>
    )
  }
  if (error && !data) {
    return (
      <WarningBanner tone="error">
        <p>
          {what[0].toUpperCase() + what.slice(1)} is unavailable right now. {error.message}
        </p>
        <button className="mt-1 underline" onClick={reload}>
          Try again
        </button>
      </WarningBanner>
    )
  }
  if (!data) return null
  if (empty?.(data)) {
    return (
      <p className="text-sm text-slate-600 dark:text-slate-400">
        {emptyMessage ?? `No ${what} yet.`}
      </p>
    )
  }
  return <>{children(data)}</>
}
