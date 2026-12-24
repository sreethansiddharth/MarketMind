import type { ReactNode } from 'react'

interface SignalWhyProps {
  why: ReactNode
  limits?: ReactNode
}

/** The "why" section every analysis panel needs: what it says, and what it cannot say. */
export function SignalWhy({ why, limits }: SignalWhyProps) {
  return (
    <details className="mt-2 text-sm">
      <summary className="cursor-pointer font-medium">Why am I seeing this?</summary>
      <div className="mt-1 space-y-1 text-slate-700 dark:text-slate-300">
        <p>{why}</p>
        {limits && (
          <p>
            <strong>Limits:</strong> {limits}
          </p>
        )}
      </div>
    </details>
  )
}
