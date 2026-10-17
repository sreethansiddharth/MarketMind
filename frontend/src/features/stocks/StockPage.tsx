import { useParams } from 'react-router-dom'
import { useApi } from '../../api/client'
import type { Indicator, StockPage as StockPayload } from '../../api/types'
import {
  AsyncView,
  Card,
  ChartPanel,
  DataAge,
  Disclaimer,
  SignalWhy,
  SourceLink,
  StatTile,
  Term,
} from '../../components'
import { formatChange, formatINR, formatNumber } from '../../lib/format'
import { Link } from 'react-router-dom'

function IndicatorCard({ ind }: { ind: Indicator }) {
  const shown =
    ind.value === null
      ? 'Not enough history'
      : ind.unit === '₹'
        ? formatINR(ind.value)
        : `${formatNumber(ind.value)} ${ind.unit}`
  return (
    <div className="rounded-lg border border-slate-200 p-3 dark:border-slate-800">
      <div className="text-sm font-semibold">
        <Term k={ind.glossary_key}>{ind.title}</Term>
      </div>
      <div className="text-lg">{shown}</div>
      <p className="text-sm">{ind.reading}</p>
      <SignalWhy why={ind.meaning} limits={ind.limits} />
    </div>
  )
}

function Change({ label, pct }: { label: string; pct: number | null | undefined }) {
  const c = formatChange(pct)
  return (
    <StatTile
      label={label}
      value={pct === null || pct === undefined ? null : `${c.arrow} ${c.text}`}
      footnote={c.word}
    />
  )
}

export function StockPage() {
  const { symbol } = useParams()
  const state = useApi<StockPayload>(`/stocks/${symbol}`)
  return (
    <AsyncView state={state} what="stock page">
      {(s) => (
        <>
          <div>
            <h1 className="text-2xl font-bold">
              {s.name}{' '}
              <span className="text-base font-normal text-slate-600 dark:text-slate-400">
                ({s.symbol})
              </span>
            </h1>
            <p className="text-sm text-slate-600 dark:text-slate-400">
              {s.type}
              {s.sector ? ` · ${s.sector}` : ''}
            </p>
            <DataAge
              asOf={s.as_of}
              delayMinutes={s.delay_minutes}
              note={s.delay_note}
              source={s.data_source}
            />
          </div>
          <Disclaimer />

          {s.status === 'unavailable' ? (
            <Card>
              <p>
                No price history is stored for {s.symbol} yet, so nothing is shown or estimated.
              </p>
            </Card>
          ) : (
            <>
              <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                <StatTile
                  label="Last close"
                  value={
                    s.summary.last_close !== undefined ? formatINR(s.summary.last_close) : null
                  }
                  footnote={s.summary.as_of ? `Close of ${s.summary.as_of}` : undefined}
                />
                <Change label="1 trading day" pct={s.summary.change_1d_pct} />
                <Change label="5 trading days" pct={s.summary.change_5d_pct} />
                <Change label="20 trading days" pct={s.summary.change_20d_pct} />
              </div>
              <ChartPanel
                title={`${s.symbol} daily close`}
                data={s.chart.map((c) => ({ date: c.date, value: c.close }))}
                markers={s.news.map((n) => ({
                  date: n.published_at.slice(0, 10),
                  label: n.publisher,
                }))}
              />
              <Card title="Indicators, in plain language">
                <div className="grid gap-3 md:grid-cols-2">
                  {s.indicators.map((i) => (
                    <IndicatorCard key={`${i.name}-${i.period}`} ind={i} />
                  ))}
                </div>
                <p className="mt-3 text-xs text-slate-600 dark:text-slate-400">
                  Indicators describe what already happened. None of them is a signal to buy or
                  sell, and none can tell you whether news is already{' '}
                  <Term k="priced_in">priced in</Term>.
                </p>
              </Card>
            </>
          )}

          <div className="grid gap-4 lg:grid-cols-2">
            <Card title="Fundamentals snapshot">
              {s.fundamentals ? (
                <dl className="grid grid-cols-2 gap-2 text-sm">
                  <dt>
                    <Term k="pe_ratio">P/E ratio</Term>
                  </dt>
                  <dd>
                    {s.fundamentals.pe_ratio === null ? 'n/a' : s.fundamentals.pe_ratio.toFixed(1)}
                  </dd>
                  <dt>Market value of company</dt>
                  <dd>
                    {s.fundamentals.market_cap === null
                      ? 'n/a'
                      : `₹${(s.fundamentals.market_cap / 1e7).toLocaleString('en-IN', { maximumFractionDigits: 0 })} crore`}
                  </dd>
                  <dt>
                    <Term k="dividend">Dividend yield</Term>
                  </dt>
                  <dd>
                    {s.fundamentals.dividend_yield_pct === null
                      ? 'n/a'
                      : `${s.fundamentals.dividend_yield_pct.toFixed(2)}%`}
                  </dd>
                  <dt>52-week range</dt>
                  <dd>
                    {s.fundamentals.week52_low === null || s.fundamentals.week52_high === null
                      ? 'n/a'
                      : `${formatINR(s.fundamentals.week52_low)} to ${formatINR(s.fundamentals.week52_high)}`}
                  </dd>
                </dl>
              ) : (
                <p className="text-sm text-slate-600 dark:text-slate-400">
                  Fundamentals unavailable right now.
                </p>
              )}
              {s.fundamentals && (
                <DataAge asOf={s.fundamentals.as_of} source={s.fundamentals.source} />
              )}
            </Card>
            <Card title="Risk notes">
              <ul className="ml-4 list-disc space-y-1 text-sm">
                {s.risk_notes.map((n) => (
                  <li key={n}>{n}</li>
                ))}
              </ul>
              <p className="mt-2 text-sm">
                <Link to="/risk">Open the risk calculator</Link>
              </p>
            </Card>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card title="Related events">
              {s.events.length === 0 ? (
                <p className="text-sm text-slate-600 dark:text-slate-400">
                  No tracked events mention this company yet.
                </p>
              ) : (
                <ul className="space-y-1 text-sm">
                  {s.events.map((e) => (
                    <li key={e.id}>
                      <Link to={`/events/${e.id}`}>{e.title}</Link>{' '}
                      <span className="text-xs text-slate-600 dark:text-slate-400">
                        ({e.type_label})
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
            <Card title="News timeline">
              {s.news.length === 0 ? (
                <p className="text-sm text-slate-600 dark:text-slate-400">
                  No recent articles mention this company.
                </p>
              ) : (
                <ul className="space-y-2">
                  {s.news.map((n) => (
                    <li key={n.id} className="text-sm">
                      <div>{n.title}</div>
                      <SourceLink
                        url={n.url}
                        publisher={n.publisher}
                        publishedAt={n.published_at}
                      />
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>
        </>
      )}
    </AsyncView>
  )
}
