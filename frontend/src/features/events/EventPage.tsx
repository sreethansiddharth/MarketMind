import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { useApi } from '../../api/client'
import type { EventDetail } from '../../api/types'
import {
  AsyncView,
  Card,
  DataAge,
  Disclaimer,
  HistoricalPanel,
  ImpactMap,
  SignalWhy,
  SourceLink,
  Term,
} from '../../components'
import { formatDateIST } from '../../lib/format'

export function EventPage() {
  const { id } = useParams()
  const state = useApi<EventDetail>(`/events/${id}`)
  const [horizon, setHorizon] = useState(5)

  return (
    <AsyncView state={state} what="event">
      {(e) => (
        <>
          <div>
            <p className="text-sm text-slate-600 dark:text-slate-400">
              {e.type_label} · {e.status === 'ongoing' ? 'ongoing' : 'resolved'}
            </p>
            <h1 className="text-2xl font-bold">{e.title}</h1>
            <p className="mt-1 text-sm">{e.summary}</p>
            <DataAge asOf={e.as_of} />
          </div>
          <Disclaimer />

          <Card title="How markets and sectors are usually affected">
            <ImpactMap
              eventLabel={e.type_label}
              edges={e.impact}
              pricedInCaveat={e.priced_in_caveat}
            />
            <SignalWhy
              why="Each row is a curated cause-and-effect link written by people, with a reason and a reference. It is not learned from data and not a forecast."
              limits="Real reactions depend on what was already expected, the size of the surprise, and what else happened that day."
            />
          </Card>

          <Card title="What happened after similar events in the past">
            <HistoricalPanel history={e.history} horizon={horizon} onHorizonChange={setHorizon} />
            <SignalWhy
              why={
                <>
                  Each number is a median of past episodes, always shown with its{' '}
                  <Term k="sample_size">sample size</Term>.
                </>
              }
              limits="A handful of hand-picked past episodes cannot show what will happen next time."
            />
          </Card>

          <Card title="Timeline of reports">
            <ol className="space-y-2">
              {e.timeline.map((a) => (
                <li key={a.article_id} className="text-sm">
                  <div className="font-medium">{a.title}</div>
                  <SourceLink url={a.url} publisher={a.publisher} publishedAt={a.published_at} />
                </li>
              ))}
            </ol>
            <p className="mt-2 text-xs text-slate-600 dark:text-slate-400">
              First reported {formatDateIST(e.started_at)}. Duplicate stories are counted once.
            </p>
          </Card>
        </>
      )}
    </AsyncView>
  )
}
