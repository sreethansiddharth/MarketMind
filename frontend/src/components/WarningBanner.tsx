import type { ReactNode } from 'react'

interface WarningBannerProps {
  children: ReactNode
  tone?: 'warning' | 'error' | 'info'
}

const TONES = {
  warning: 'border-amber-400 bg-amber-50 text-amber-900 dark:bg-amber-950 dark:text-amber-100',
  error: 'border-red-400 bg-red-50 text-red-900 dark:bg-red-950 dark:text-red-100',
  info: 'border-sky-400 bg-sky-50 text-sky-900 dark:bg-sky-950 dark:text-sky-100',
}
const ICONS = { warning: '⚠', error: '✖', info: 'ⓘ' }

export function WarningBanner({ children, tone = 'warning' }: WarningBannerProps) {
  return (
    <div
      role={tone === 'error' ? 'alert' : 'status'}
      className={`flex gap-2 rounded-md border-l-4 px-3 py-2 text-sm ${TONES[tone]}`}
    >
      <span aria-hidden="true">{ICONS[tone]}</span>
      <div>{children}</div>
    </div>
  )
}
