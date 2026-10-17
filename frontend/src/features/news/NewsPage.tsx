import { useSearchParams } from 'react-router-dom'
import type { NewsResponse } from '../../api/types'
import { useApi } from '../../api/client'
import { AsyncView, DataAge } from '../../components'
import { NewsCard } from './NewsCard'

const TAGS = [
  ['', 'All topics'],
  ['war', 'War / conflict'],
  ['sanction', 'Sanctions'],
  ['rate_decision', 'Interest rates'],
  ['budget', 'Budget'],
  ['election', 'Elections'],
  ['oil_spike', 'Oil move'],
  ['gold_move', 'Gold move'],
  ['disaster', 'Natural disaster'],
  ['policy', 'Policy / regulation'],
  ['macro', 'Economy'],
  ['company', 'Company news'],
]

export function NewsPage() {
  const [params, setParams] = useSearchParams()
  const tag = params.get('tag') ?? ''
  const instrument = params.get('instrument') ?? ''
  const qs = new URLSearchParams({ limit: '40' })
  if (tag) qs.set('tag', tag)
  if (instrument) qs.set('instrument', instrument)
  const state = useApi<NewsResponse>(`/news?${qs.toString()}`)

  const update = (key: string, value: string) => {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    setParams(next)
  }

  return (
    <>
      <h1 className="text-2xl font-bold">News, explained</h1>
      <p className="text-sm text-slate-700 dark:text-slate-300">
        Headlines tagged by simple keyword rules. Tags show how strong the keyword match was, not
        whether the news matters for prices.
      </p>
      <div className="flex flex-wrap gap-3">
        <label className="text-sm">
          Topic{' '}
          <select
            className="rounded border border-slate-300 bg-white px-2 py-1 dark:border-slate-600 dark:bg-slate-800"
            value={tag}
            onChange={(e) => update('tag', e.target.value)}
          >
            {TAGS.map(([v, l]) => (
              <option key={v} value={v}>
                {l}
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm">
          Stock or index symbol{' '}
          <input
            className="w-32 rounded border border-slate-300 bg-white px-2 py-1 dark:border-slate-600 dark:bg-slate-800"
            value={instrument}
            placeholder="e.g. TCS"
            onChange={(e) => update('instrument', e.target.value.toUpperCase())}
          />
        </label>
      </div>
      <AsyncView
        state={state}
        what="news"
        empty={(d) => d.items.length === 0}
        emptyMessage="No matching articles yet. News is fetched every 20 minutes or so."
      >
        {(d) => (
          <>
            <DataAge asOf={d.as_of} source={d.data_source} />
            <div className="space-y-3">
              {d.items.map((n) => (
                <NewsCard key={n.id} item={n} />
              ))}
            </div>
          </>
        )}
      </AsyncView>
    </>
  )
}
