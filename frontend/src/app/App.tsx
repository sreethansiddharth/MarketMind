import { Suspense, lazy, useEffect, useMemo, useState } from 'react'
import { NavLink, Route, Routes } from 'react-router-dom'
import { useApi } from '../api/client'
import type { GlossaryTerm } from '../api/types'
import { GlossaryContext } from '../components/Term'
import { DashboardPage } from '../features/dashboard/DashboardPage'
import { EventPage } from '../features/events/EventPage'
import { EventsPage } from '../features/events/EventsPage'
import { LearnPage } from '../features/learn/LearnPage'
import { LimitsPage } from '../features/learn/LimitsPage'
import { NewsPage } from '../features/news/NewsPage'
import { PaperPage } from '../features/paper/PaperPage'
import { RiskPage } from '../features/risk/RiskPage'
import { StocksIndexPage } from '../features/stocks/StocksIndexPage'

// The stock page pulls in the chart library, so load it only when visited.
const StockPage = lazy(() =>
  import('../features/stocks/StockPage').then((m) => ({ default: m.StockPage })),
)

const NAV = [
  ['/', 'Dashboard'],
  ['/news', 'News'],
  ['/events', 'Events'],
  ['/stocks', 'Stocks'],
  ['/risk', 'Risk calculator'],
  ['/paper', 'Paper trading'],
  ['/learn', 'Learn'],
] as const

function useDarkMode() {
  const [dark, setDark] = useState(() => {
    try {
      return localStorage.getItem('mm-theme') === 'dark'
    } catch {
      return false // storage can be blocked; light is the default
    }
  })
  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
    try {
      localStorage.setItem('mm-theme', dark ? 'dark' : 'light')
    } catch {
      /* ignore */
    }
  }, [dark])
  return [dark, setDark] as const
}

export function App() {
  const glossary = useApi<{ items: GlossaryTerm[] }>('/glossary')
  const byKey = useMemo(
    () => Object.fromEntries((glossary.data?.items ?? []).map((t) => [t.key, t])),
    [glossary.data],
  )
  const [dark, setDark] = useDarkMode()

  return (
    <GlossaryContext.Provider value={byKey}>
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:bg-white focus:p-2"
      >
        Skip to content
      </a>
      <header className="border-b border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
          <NavLink
            to="/"
            className="text-lg font-bold text-brand-900 no-underline dark:text-sky-300"
          >
            MarketMind
          </NavLink>
          <nav aria-label="Main" className="flex flex-1 flex-wrap gap-x-4 gap-y-1 text-sm">
            {NAV.map(([to, label]) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                className={({ isActive }) =>
                  isActive ? 'font-semibold underline' : 'no-underline'
                }
              >
                {label}
              </NavLink>
            ))}
          </nav>
          <button
            className="rounded border border-slate-300 px-2 py-1 text-xs dark:border-slate-600"
            aria-pressed={dark}
            onClick={() => setDark(!dark)}
          >
            {dark ? 'Light mode' : 'Dark mode'}
          </button>
        </div>
      </header>
      <main id="main" className="mx-auto max-w-6xl space-y-4 px-4 py-6">
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/news" element={<NewsPage />} />
          <Route path="/events" element={<EventsPage />} />
          <Route path="/events/:id" element={<EventPage />} />
          <Route path="/stocks" element={<StocksIndexPage />} />
          <Route
            path="/stocks/:symbol"
            element={
              <Suspense fallback={<p role="status">Loading…</p>}>
                <StockPage />
              </Suspense>
            }
          />
          <Route path="/risk" element={<RiskPage />} />
          <Route path="/paper" element={<PaperPage />} />
          <Route path="/learn" element={<LearnPage />} />
          <Route path="/learn/limits" element={<LimitsPage />} />
          <Route path="*" element={<p>Page not found.</p>} />
        </Routes>
      </main>
      <footer className="mx-auto max-w-6xl px-4 pb-8 text-xs text-slate-600 dark:text-slate-400">
        MarketMind is an educational tool. Data comes from free, unofficial sources and is delayed;
        it is never a real-time exchange feed. Nothing here is a recommendation to buy or sell.
      </footer>
    </GlossaryContext.Provider>
  )
}
