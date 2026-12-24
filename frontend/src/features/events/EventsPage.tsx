import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useApi } from '../../api/client'
import type { EventListItem, History } from '../../api/types'
import { AsyncView, Card, DataAge, Disclaimer, HistoricalPanel } from '../../components'
import { formatDateIST } from '../../lib/format'

const HISTORY_TYPES = [
  ['oil_spike', 'Oil spikes'],
  ['war', 'War / conflict'],
  ['rate_decision', 'RBI rate changes'],
  ['budget', 'Union Budget'],
  ['election', 'General election results'],
]

export function EventsPage() {
  const events = useApi<{ as_of: string; items: EventListItem[] }>('/events?limit=50')
  const [type, setType] = useState('oil_spike')
  const [horizon, setHorizon] = useState(5)
  const history = useApi<History>(`/events/history?type=${type}`)

  return (
    <>
      <h1 className="text-2xl font-bold">Events</h1>
      <Disclaimer />
      <Card title="Events detected in the news">
        <AsyncView
          state={events}
          what="events"
          empty={(d) => d.items.length === 0}
          emptyMessage="No events detected yet. They appear once news has been fetched and tagged."
        >
          {(d) => (
            <>
              <DataAge asOf={d.as_of} />
              <ul className="mt-2 divide-y divide-slate-100 dark:divide-slate-800">
                {d.items.map((e) => (
                  <li key={e.id} className="py-2">
                    <Link to={`/events/${e.id}`} className="font-medium">
                      {e.title}
                    </Link>
                    <div className="text-xs text-slate-600 dark:text-slate-400">
                      {e.type_label} · {e.status} · first reported {formatDateIST(e.started_at)} ·{' '}
                      {e.article_count} article(s), {e.publisher_count} publisher(s)
                    </div>
                  </li>
                ))}
              </ul>
            </>
          )}
        </AsyncView>
      </Card>

      <Card title="Explore past reactions by type of event">
        <label className="mb-3 block text-sm">
          Type of event{' '}
          <select
            className="rounded border border-slate-300 bg-white px-2 py-1 dark:border-slate-600 dark:bg-slate-800"
            value={type}
            onChange={(e) => setType(e.target.value)}
          >
            {HISTORY_TYPES.map(([v, l]) => (
              <option key={v} value={v}>
                {l}
              </option>
            ))}
          </select>
        </label>
        <AsyncView state={history} what="historical reactions">
          {(h) => <HistoricalPanel history={h} horizon={horizon} onHorizonChange={setHorizon} />}
        </AsyncView>
      </Card>
    </>
  )
}
