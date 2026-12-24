import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { ApiError, api } from '../../api/client'
import type { PaperAccount, PaperTrade } from '../../api/types'
import { Card, DataAge, Disclaimer, StatTile, Term, WarningBanner } from '../../components'
import { formatChange, formatDateIST, formatINR } from '../../lib/format'

const KEY = 'mm-paper-account'
const MIN_NOTE = 10
const INPUT =
  'mt-1 w-full rounded border border-slate-300 bg-white px-2 py-1 dark:border-slate-600 dark:bg-slate-800'

function storedId(): number | null {
  try {
    const v = localStorage.getItem(KEY)
    return v ? Number(v) : null
  } catch {
    return null // storage may be blocked; the user just creates a new account
  }
}
function saveId(id: number) {
  try {
    localStorage.setItem(KEY, String(id))
  } catch {
    /* ignore */
  }
}

export function PaperPage() {
  const [account, setAccount] = useState<PaperAccount | null>(null)
  const [trades, setTrades] = useState<PaperTrade[]>([])
  const [loadError, setLoadError] = useState<string | null>(null)

  const load = useCallback(async (id: number) => {
    try {
      const [a, t] = await Promise.all([
        api.get<PaperAccount>(`/paper/accounts/${id}`),
        api.get<{ items: PaperTrade[] }>(`/paper/accounts/${id}/trades`),
      ])
      setAccount(a)
      setTrades(t.items)
      setLoadError(null)
    } catch (e) {
      setLoadError((e as ApiError).message)
    }
  }, [])

  useEffect(() => {
    const id = storedId()
    if (id) void load(id)
  }, [load])

  const create = async () => {
    try {
      const a = await api.post<PaperAccount>('/paper/accounts', { name: 'My paper account' })
      saveId(a.id)
      await load(a.id)
    } catch (e) {
      setLoadError((e as ApiError).message)
    }
  }

  return (
    <>
      <h1 className="text-2xl font-bold">
        <Term k="paper_trading">Paper trading</Term>
      </h1>
      <p className="text-sm text-slate-700 dark:text-slate-300">
        Practise with pretend money. Every trade needs a written reason, because explaining your
        thinking is how you learn. Fills are simulated at the last stored daily close, not at a live
        price.
      </p>
      <Disclaimer />
      {loadError && <WarningBanner tone="error">{loadError}</WarningBanner>}
      {!account ? (
        <Card>
          <p className="mb-3 text-sm">
            You do not have a paper account yet. It starts with ₹5,00,000 of pretend cash.
          </p>
          <button className="rounded bg-brand-600 px-3 py-1.5 text-white" onClick={create}>
            Create paper account
          </button>
        </Card>
      ) : (
        <>
          <Summary account={account} />
          <div className="grid gap-4 lg:grid-cols-2">
            <TradeForm account={account} onDone={() => load(account.id)} />
            <Positions account={account} />
          </div>
          <Journal trades={trades} />
        </>
      )}
    </>
  )
}

function Summary({ account }: { account: PaperAccount }) {
  const pnl = formatChange(account.pnl_pct)
  return (
    <Card title={account.name}>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <StatTile label="Cash" value={formatINR(account.cash)} />
        <StatTile label="Total value" value={formatINR(account.total_value)} />
        <StatTile
          label="Profit / loss"
          value={`${pnl.arrow} ${formatINR(Math.abs(account.pnl))}`}
          footnote={`${pnl.word} ${pnl.text} vs starting cash`}
        />
        <StatTile
          label="Max loss per trade"
          value={`${account.max_loss_pct}%`}
          footnote={<Term k="stop_loss">with a stop-loss</Term>}
        />
      </div>
      <div className="mt-2">
        <DataAge asOf={account.as_of} />
        <p className="text-xs text-slate-600 dark:text-slate-400">{account.note}</p>
        {account.unpriced_symbols.length > 0 && (
          <WarningBanner>
            No price available for {account.unpriced_symbols.join(', ')}, so they are left out of
            total value.
          </WarningBanner>
        )}
      </div>
    </Card>
  )
}

function Positions({ account }: { account: PaperAccount }) {
  return (
    <Card title="Positions">
      {account.positions.length === 0 ? (
        <p className="text-sm text-slate-600 dark:text-slate-400">No open positions.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm" aria-label="Positions">
            <thead className="text-xs uppercase text-slate-600 dark:text-slate-400">
              <tr>
                <th>Symbol</th>
                <th>Shares</th>
                <th>Avg price</th>
                <th>Last close</th>
                <th>P&amp;L</th>
              </tr>
            </thead>
            <tbody>
              {account.positions.map((p) => {
                const c = formatChange(p.unrealised_pnl === null ? null : p.unrealised_pnl)
                return (
                  <tr key={p.symbol}>
                    <td>{p.symbol}</td>
                    <td>{p.qty}</td>
                    <td>{formatINR(p.avg_price)}</td>
                    <td>{p.last_close === null ? 'n/a' : formatINR(p.last_close)}</td>
                    <td>
                      {p.unrealised_pnl === null
                        ? 'n/a'
                        : `${c.arrow} ${formatINR(Math.abs(p.unrealised_pnl))}`}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  )
}

function TradeForm({ account, onDone }: { account: PaperAccount; onDone: () => void }) {
  const [symbol, setSymbol] = useState('')
  const [side, setSide] = useState<'buy' | 'sell'>('buy')
  const [qty, setQty] = useState('1')
  const [stop, setStop] = useState('')
  const [note, setNote] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const noteOk = note.trim().length >= MIN_NOTE

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setError(null)
    setOk(null)
    setBusy(true)
    try {
      await api.post(`/paper/accounts/${account.id}/trades`, {
        symbol: symbol.trim().toUpperCase(),
        side,
        qty: Number(qty),
        reason_note: note,
        stop_loss_price: stop.trim() === '' ? null : Number(stop),
      })
      setOk('Trade recorded in your journal.')
      setNote('')
      onDone()
    } catch (err) {
      setError((err as ApiError).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Card title="Place a practice trade">
      <form className="space-y-3" onSubmit={submit}>
        <div className="grid grid-cols-2 gap-3">
          <label className="block text-sm">
            Symbol
            <input
              className={INPUT}
              required
              value={symbol}
              placeholder="e.g. TCS"
              onChange={(e) => setSymbol(e.target.value)}
            />
          </label>
          <label className="block text-sm">
            Buy or sell
            <select
              className={INPUT}
              value={side}
              onChange={(e) => setSide(e.target.value as 'buy' | 'sell')}
            >
              <option value="buy">Buy</option>
              <option value="sell">Sell</option>
            </select>
          </label>
          <label className="block text-sm">
            Shares
            <input
              className={INPUT}
              required
              type="number"
              min={1}
              step={1}
              value={qty}
              onChange={(e) => setQty(e.target.value)}
            />
          </label>
          <label className="block text-sm">
            <Term k="stop_loss">Stop-loss</Term> (₹, optional)
            <input
              className={INPUT}
              type="number"
              min={0}
              step="any"
              value={stop}
              onChange={(e) => setStop(e.target.value)}
            />
          </label>
        </div>
        <label className="block text-sm">
          Why are you making this trade? (required, at least {MIN_NOTE} characters)
          <textarea
            className={INPUT}
            rows={3}
            value={note}
            onChange={(e) => setNote(e.target.value)}
          />
          <span className="text-xs text-slate-600 dark:text-slate-400">
            {note.trim().length}/{MIN_NOTE} characters minimum
          </span>
        </label>
        <p className="text-xs text-slate-600 dark:text-slate-400">
          With a stop-loss, a buy is rejected if the loss at the stop would exceed{' '}
          {account.max_loss_pct}% of your account value.
        </p>
        {error && <WarningBanner tone="error">{error}</WarningBanner>}
        {ok && <WarningBanner tone="info">{ok}</WarningBanner>}
        <button
          disabled={busy || !noteOk}
          className="rounded bg-brand-600 px-3 py-1.5 text-white disabled:opacity-50"
        >
          Record practice trade
        </button>
      </form>
    </Card>
  )
}

function Journal({ trades }: { trades: PaperTrade[] }) {
  return (
    <Card title="Trade journal">
      {trades.length === 0 ? (
        <p className="text-sm text-slate-600 dark:text-slate-400">
          No trades yet. Your reasons will appear here.
        </p>
      ) : (
        <ul className="divide-y divide-slate-100 dark:divide-slate-800">
          {trades.map((t) => (
            <li key={t.id} className="py-2 text-sm">
              <div className="font-medium">
                {t.side === 'buy' ? 'Bought' : 'Sold'} {t.qty} × {t.symbol} at {formatINR(t.price)}
              </div>
              <div className="text-xs text-slate-600 dark:text-slate-400">
                {formatDateIST(t.executed_at)} · simulated fill at the close of{' '}
                {t.price_as_of ?? 'unknown date'}
                {t.risk_amount !== null ? ` · risk at stop ${formatINR(t.risk_amount)}` : ''}
              </div>
              <div>“{t.reason_note}”</div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  )
}
