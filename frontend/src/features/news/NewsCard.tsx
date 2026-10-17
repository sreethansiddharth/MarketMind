import { Link } from 'react-router-dom'
import type { NewsItem } from '../../api/types'
import { SourceLink, Term } from '../../components'
import { SENTIMENT_LABEL } from '../../lib/format'

export function NewsCard({ item }: { item: NewsItem }) {
  return (
    <article className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
      <h3 className="font-semibold">
        <a href={item.url} target="_blank" rel="noopener noreferrer">
          {item.title}
        </a>
      </h3>
      <div className="mt-1">
        <SourceLink url={item.url} publisher={item.publisher} publishedAt={item.published_at}>
          Source article
        </SourceLink>
      </div>
      {item.excerpt && (
        <p className="mt-2 text-sm text-slate-700 dark:text-slate-300">{item.excerpt}</p>
      )}
      <div className="mt-2 flex flex-wrap gap-1.5 text-xs">
        {item.tags.map((t) => (
          <span
            key={t.type}
            className="rounded-full bg-brand-50 px-2 py-0.5 text-brand-900"
            title={`Matched: ${t.matched}`}
          >
            {t.label} · {t.confidence} match
          </span>
        ))}
        {item.sentiment && (
          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-slate-900 dark:bg-slate-800 dark:text-slate-100">
            <Term k="sentiment">{SENTIMENT_LABEL[item.sentiment.label]}</Term> (context only)
          </span>
        )}
        {item.instruments.map((i) => (
          <Link
            key={i.symbol}
            to={`/stocks/${i.symbol}`}
            className="rounded-full border border-slate-300 px-2 py-0.5 no-underline dark:border-slate-600"
          >
            {i.symbol}
          </Link>
        ))}
      </div>
      {item.why_it_matters && (
        <p className="mt-2 text-sm">
          <strong>Why this matters:</strong> {item.why_it_matters}
        </p>
      )}
      {item.also_reported_by.length > 0 && (
        <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
          Also reported by {item.also_reported_by.join(', ')}.
        </p>
      )}
    </article>
  )
}
