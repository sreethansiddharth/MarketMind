/** Formatters. Every number gets a unit; every date is shown in Asia/Kolkata. */

export function formatINR(value: number, digits = 2): string {
  return `₹${value.toLocaleString('en-IN', { minimumFractionDigits: digits, maximumFractionDigits: digits })}`
}

export function formatNumber(value: number, digits = 2): string {
  return value.toLocaleString('en-IN', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  })
}

/** "▲ +1.25%" / "▼ −0.40%" / "■ 0.00%": arrow + sign + word so colour is never the only cue. */
export function formatChange(pct: number | null | undefined): {
  text: string
  arrow: string
  word: string
} {
  if (pct === null || pct === undefined || Number.isNaN(pct))
    return { text: 'n/a', arrow: '', word: 'unavailable' }
  const rounded = Math.round(pct * 100) / 100
  if (rounded === 0) return { text: '0.00%', arrow: '■', word: 'unchanged' }
  const up = rounded > 0
  return {
    text: `${up ? '+' : '−'}${Math.abs(rounded).toFixed(2)}%`,
    arrow: up ? '▲' : '▼',
    word: up ? 'up' : 'down',
  }
}

export function formatPct(value: number | null | undefined, digits = 1): string {
  return value === null || value === undefined ? 'n/a' : `${value.toFixed(digits)}%`
}

const DATE_ONLY = /^\d{4}-\d{2}-\d{2}$/

export function formatDateIST(iso: string): string {
  if (DATE_ONLY.test(iso)) {
    return new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeZone: 'UTC' }).format(
      new Date(`${iso}T00:00:00Z`),
    )
  }
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  return `${new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Kolkata' }).format(d)} IST`
}

export function ageLabel(iso: string, now: Date = new Date()): string {
  const then = new Date(iso).getTime()
  if (Number.isNaN(then)) return ''
  const mins = Math.round((now.getTime() - then) / 60000)
  if (mins < 1) return 'just now'
  if (mins < 60) return `${mins} min ago`
  const hrs = Math.round(mins / 60)
  if (hrs < 48) return `${hrs} h ago`
  return `${Math.round(hrs / 24)} days ago`
}

export const SENTIMENT_LABEL: Record<string, string> = {
  pos: 'Positive tone',
  neg: 'Negative tone',
  neu: 'Neutral tone',
}
