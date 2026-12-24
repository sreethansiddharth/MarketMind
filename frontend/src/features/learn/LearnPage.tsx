import { useEffect, useMemo, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { useGlossary } from '../../components/Term'
import { Card } from '../../components'

export function LearnPage() {
  const glossary = useGlossary()
  const [q, setQ] = useState('')
  const { hash } = useLocation()
  const terms = useMemo(
    () =>
      Object.values(glossary)
        .filter((t) => `${t.title} ${t.plain_explanation}`.toLowerCase().includes(q.toLowerCase()))
        .sort((a, b) => a.title.localeCompare(b.title)),
    [glossary, q],
  )
  useEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView()
  }, [hash, terms.length])

  return (
    <>
      <h1 className="text-2xl font-bold">Learn</h1>
      <p className="text-sm">
        Plain-language definitions. Also read{' '}
        <Link to="/learn/limits">what MarketMind can’t tell you</Link>.
      </p>
      <label className="block text-sm">
        Search the glossary{' '}
        <input
          className="ml-1 w-64 rounded border border-slate-300 bg-white px-2 py-1 dark:border-slate-600 dark:bg-slate-800"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
      </label>
      {terms.length === 0 ? (
        <p className="text-sm text-slate-600 dark:text-slate-400">
          {Object.keys(glossary).length === 0
            ? 'Glossary unavailable right now.'
            : 'No terms match your search.'}
        </p>
      ) : (
        <div className="grid gap-3 md:grid-cols-2">
          {terms.map((t) => (
            <section key={t.key} id={t.key}>
              <Card title={t.title}>
                <p className="text-sm">{t.plain_explanation}</p>
                <p className="mt-1 text-sm text-slate-700 dark:text-slate-300">
                  <strong>Example:</strong> {t.example}
                </p>
                {t.related_terms.length > 0 && (
                  <p className="mt-1 text-xs">
                    Related:{' '}
                    {t.related_terms.map((r, i) => (
                      <span key={r}>
                        {i > 0 && ', '}
                        <a href={`#${r}`}>{glossary[r]?.title ?? r}</a>
                      </span>
                    ))}
                  </p>
                )}
              </Card>
            </section>
          ))}
        </div>
      )}
    </>
  )
}
