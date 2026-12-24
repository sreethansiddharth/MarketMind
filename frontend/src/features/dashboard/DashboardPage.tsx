import { Link } from 'react-router-dom'
import { useApi } from '../../api/client'
import type { EventListItem, NewsResponse, Overview, OverviewItem } from '../../api/types'
import { AsyncView, Card, DataAge, StatTile, Term, WarningBanner } from '../../components'
import { formatDateIST, formatINR, formatNumber } from '../../lib/format'
import { NewsCard } from '../news/NewsCard'

const LABELS: Record<string, { term: string; unit: (v: number) => string }> = {
  NIFTY: { term: 'nifty', unit: (v) => `${formatNumber(v)} pts` },
  SENSEX: { term: 'sensex', unit: (v) => `${formatNumber(v)} pts` },
  INDIAVIX: { term: 'vix', unit: (v) => `${formatNumber(v)} pts` },
  BRENT: { term: 'commodity', unit: (v) => `$${formatNumber(v)} /barrel` },
  GOLD: { term: 'commodity', unit: (v) => `$${formatNumber(v)} /oz` },
  USDINR: { term: 'forex', unit: (v) => formatINR(v) + ' per $1' },
}

function Tile({ item }: { item: OverviewItem }) {
  const meta = LABELS[item.symbol]
  return (
    <StatTile
      label={meta ? <Term k={meta.term}>{item.name}</Term> : item.name}
      value={item.status === 'ok' && item.value !== null && meta ? meta.unit(item.value) : null}
      changePct={item.status === 'ok' ? item.change_pct : undefined}
      footnote={item.value_date ? `Close of ${formatDateIST(item.value_date)}` : undefined}
    />
  )
}

export function DashboardPage() {
  const overview = useApi<Overview>('/market/overview')
  const events = useApi<{ items: EventListItem[] }>('/events?limit=5')
  const news = useApi<NewsResponse>('/news?limit=6')
  const allUnavailable = overview.data?.items.every((i) => i.status === 'unavailable')

  return (
    <>
      <h1 className="text-2xl font-bold">How is the market doing, and why?</h1>
      <p className="text-sm text-slate-700 dark:text-slate-300">
        MarketMind explains how news and events move markets. It teaches and shows evidence; it
        never tells you what to buy or sell.
      </p>

      <Card title="Market overview">
        <AsyncView state={overview} what="market overview">
          {(d) => (
            <>
              {allUnavailable && (
                <div className="mb-3">
                  <WarningBanner>
                    No price data has been loaded yet. The first price refresh runs shortly after
                    the server starts. Nothing is estimated in the meantime.
                  </WarningBanner>
                </div>
              )}
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {d.items.map((i) => (
                  <Tile key={i.symbol} item={i} />
                ))}
                <StatTile
                  label={<Term k="repo_rate">{d.rate_context.label}</Term>}
                  value={
                    d.rate_context.value_pct !== null
                      ? `${d.rate_context.value_pct.toFixed(2)}%`
                      : null
                  }
                  footnote={
                    <>
                      {d.rate_context.note}{' '}
                      <a href={d.rate_context.source_url} target="_blank" rel="noopener noreferrer">
                        RBI
                      </a>
                    </>
                  }
                />
              </div>
              <div className="mt-3">
                <DataAge
                  asOf={d.as_of}
                  delayMinutes={d.delay_minutes}
                  note={d.delay_note}
                  source={d.data_source}
                />
                <p className="text-xs text-slate-600 dark:text-slate-400">{d.delay_note}</p>
              </div>
            </>
          )}
        </AsyncView>
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card
          title="Events being tracked"
          actions={
            <Link to="/events" className="text-sm">
              All events
            </Link>
          }
        >
          <AsyncView
            state={events}
            what="events"
            empty={(d) => d.items.length === 0}
            emptyMessage="No events detected yet. They appear once news has been fetched and tagged."
          >
            {(d) => (
              <ul className="space-y-2">
                {d.items.map((e) => (
                  <li key={e.id}>
                    <Link to={`/events/${e.id}`} className="font-medium">
                      {e.title}
                    </Link>
                    <div className="text-xs text-slate-600 dark:text-slate-400">
                      {e.type_label} · {e.status} · {e.article_count} article(s) from{' '}
                      {e.publisher_count} publisher(s)
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </AsyncView>
        </Card>
        <Card
          title="Latest tagged news"
          actions={
            <Link to="/news" className="text-sm">
              All news
            </Link>
          }
        >
          <AsyncView
            state={news}
            what="news"
            empty={(d) => d.items.length === 0}
            emptyMessage="No articles yet."
          >
            {(d) => (
              <div className="space-y-3">
                {d.items.slice(0, 4).map((n) => (
                  <NewsCard key={n.id} item={n} />
                ))}
              </div>
            )}
          </AsyncView>
        </Card>
      </div>
    </>
  )
}
