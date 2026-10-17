import { useEffect, useState } from 'react'
import { ApiError, api } from '../../api/client'
import type { PositionSize } from '../../api/types'
import { Card, Disclaimer, SignalWhy, Term, WarningBanner } from '../../components'
import { formatINR } from '../../lib/format'

function num(s: string): number | null {
  if (s.trim() === '') return null
  const n = Number(s.replace(/,/g, ''))
  return Number.isFinite(n) ? n : null
}

const INPUT =
  'mt-1 w-full rounded border border-slate-300 bg-white px-2 py-1 dark:border-slate-600 dark:bg-slate-800'

export function RiskPage() {
  const [capital, setCapital] = useState('500000')
  const [maxLoss, setMaxLoss] = useState('1')
  const [entry, setEntry] = useState('100')
  const [stop, setStop] = useState('95')
  const [result, setResult] = useState<PositionSize | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const c = num(capital)
    const m = num(maxLoss)
    const e = num(entry)
    if (c === null || m === null || e === null) {
      setResult(null)
      setError('Fill in capital, maximum loss and entry price to see results.')
      return
    }
    const handle = setTimeout(() => {
      api
        .post<PositionSize>('/risk/position-size', {
          capital: c,
          max_loss_pct: m,
          entry_price: e,
          stop_loss_price: num(stop),
        })
        .then((r) => {
          setResult(r)
          setError(null)
        })
        .catch((err: ApiError) => {
          setResult(null)
          setError(err.message)
        })
    }, 300)
    return () => clearTimeout(handle)
  }, [capital, maxLoss, entry, stop])

  return (
    <>
      <h1 className="text-2xl font-bold">Risk calculator</h1>
      <p className="text-sm text-slate-700 dark:text-slate-300">
        Work out how many shares keep your loss small if a trade goes wrong. This is a planning aid:
        the numbers come from the formulas below, not from a view on any stock.
      </p>
      <Disclaimer />
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Your numbers">
          <form className="space-y-3" onSubmit={(e) => e.preventDefault()}>
            <label className="block text-sm">
              Your capital (₹)
              <input
                className={INPUT}
                inputMode="decimal"
                value={capital}
                onChange={(e) => setCapital(e.target.value)}
              />
            </label>
            <label className="block text-sm">
              Most you accept losing on one trade (% of capital)
              <input
                className={INPUT}
                inputMode="decimal"
                value={maxLoss}
                onChange={(e) => setMaxLoss(e.target.value)}
              />
            </label>
            <label className="block text-sm">
              Entry price (₹ per share)
              <input
                className={INPUT}
                inputMode="decimal"
                value={entry}
                onChange={(e) => setEntry(e.target.value)}
              />
            </label>
            <label className="block text-sm">
              <Term k="stop_loss">Stop-loss</Term> price (₹ per share, below entry)
              <input
                className={INPUT}
                inputMode="decimal"
                value={stop}
                placeholder="leave empty to see the warning"
                onChange={(e) => setStop(e.target.value)}
              />
            </label>
          </form>
        </Card>
        <Card title={<Term k="position_size">Position size</Term>}>
          <div aria-live="polite" className="space-y-3">
            {error && <WarningBanner tone="error">{error}</WarningBanner>}
            {result?.warnings.map((w) => (
              <WarningBanner key={w}>{w}</WarningBanner>
            ))}
            {result && (
              <dl className="grid grid-cols-2 gap-2 text-sm">
                <dt>Money at risk</dt>
                <dd className="font-semibold">{formatINR(result.risk_amount)}</dd>
                <dt>Risk per share</dt>
                <dd>
                  {result.per_share_risk === null
                    ? 'needs a stop-loss'
                    : formatINR(result.per_share_risk)}
                </dd>
                <dt>Maximum shares</dt>
                <dd className="font-semibold">
                  {result.max_shares === null
                    ? 'needs a stop-loss'
                    : result.max_shares.toLocaleString('en-IN')}
                </dd>
                <dt>Position value</dt>
                <dd>{result.position_value === null ? 'n/a' : formatINR(result.position_value)}</dd>
                <dt>Share of your capital</dt>
                <dd>
                  {result.position_pct_of_capital === null
                    ? 'n/a'
                    : `${result.position_pct_of_capital.toFixed(1)}%`}
                </dd>
              </dl>
            )}
          </div>
          <SignalWhy
            why={
              result ? (
                <ul className="ml-4 list-disc">
                  {Object.entries(result.formulas).map(([k, f]) => (
                    <li key={k}>
                      <code>{k}</code> = {f}
                    </li>
                  ))}
                </ul>
              ) : (
                'Enter valid numbers to see the formulas.'
              )
            }
            limits="A stop-loss is not guaranteed: prices can jump past it (gaps), so the real loss can be larger."
          />
        </Card>
      </div>
    </>
  )
}
