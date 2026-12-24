import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useApi } from '../../api/client'
import { AsyncView, Card } from '../../components'

interface SearchResult {
  items: { symbol: string; name: string; type: string; sector: string | null }[]
}

export function StocksIndexPage() {
  const [q, setQ] = useState('')
  const state = useApi<SearchResult>(`/stocks/search?q=${encodeURIComponent(q.trim() || 'a')}`)
  return (
    <>
      <h1 className="text-2xl font-bold">Stocks and indices</h1>
      <label className="block text-sm">
        Search by name or symbol{' '}
        <input
          className="ml-1 w-64 rounded border border-slate-300 bg-white px-2 py-1 dark:border-slate-600 dark:bg-slate-800"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="e.g. Infosys or TCS"
        />
      </label>
      <Card>
        <AsyncView
          state={state}
          what="search results"
          empty={(d) => d.items.length === 0}
          emptyMessage="Nothing matches that search."
        >
          {(d) => (
            <ul className="grid gap-2 sm:grid-cols-2">
              {d.items.map((i) => (
                <li key={i.symbol}>
                  <Link to={`/stocks/${i.symbol}`} className="font-medium">
                    {i.name}
                  </Link>{' '}
                  <span className="text-xs text-slate-600 dark:text-slate-400">
                    {i.symbol} · {i.type}
                    {i.sector ? ` · ${i.sector}` : ''}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </AsyncView>
      </Card>
    </>
  )
}
