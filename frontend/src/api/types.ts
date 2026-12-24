export interface Meta {
  as_of: string | null
  data_source?: string
  delay_minutes?: number
  delay_note?: string
}

export interface OverviewItem {
  symbol: string
  name: string
  type: string
  status: 'ok' | 'unavailable'
  value: number | null
  prev_value: number | null
  change_pct: number | null
  value_date: string | null
  fetched_at: string | null
}
export interface Overview extends Meta {
  items: OverviewItem[]
  rate_context: {
    label: string
    glossary_key: string
    source_url: string
    status: 'ok' | 'unavailable'
    value_pct: number | null
    as_of: string | null
    note: string
  }
}

export interface NewsTag {
  type: string
  label: string
  confidence: 'low' | 'medium' | 'high'
  matched: string
}
export interface NewsItem {
  id: number
  title: string
  excerpt: string
  publisher: string
  url: string
  published_at: string
  tags: NewsTag[]
  sentiment: { label: 'pos' | 'neg' | 'neu'; score_band: string; model: string } | null
  instruments: { symbol: string; name: string; match_type: string }[]
  also_reported_by: string[]
  why_it_matters: string | null
}
export interface NewsResponse extends Meta {
  count: number
  items: NewsItem[]
}

export interface EventListItem {
  id: number
  type: string
  type_label: string
  title: string
  status: 'ongoing' | 'resolved'
  started_at: string
  ended_at: string | null
  article_count: number
  publisher_count: number
}

export interface ImpactEdge {
  target: string
  label: string
  direction: 'up' | 'down' | 'mixed'
  direction_label: string
  rationale: string
  source_url: string
}

export interface HistoryEpisode {
  event_date: string
  start: string
  end: string
  return_pct: number
  label: string | null
}
export interface HistoryStudy {
  target: string
  label: string | null
  horizon_days: number
  n_episodes: number
  too_few: boolean
  median_return_pct: number | null
  pct_positive: number | null
  min_return_pct: number | null
  max_return_pct: number | null
  episodes: HistoryEpisode[]
  message: string
  computed_at: string
  method_version: string
}
export interface History extends Meta {
  event_type: string
  description: string | null
  note: string | null
  method: string
  limits: string
  status: 'ok' | 'not_computed'
  studies: HistoryStudy[]
}

export interface EventDetail extends Meta {
  id: number
  type: string
  type_label: string
  title: string
  summary: string
  status: 'ongoing' | 'resolved'
  started_at: string
  ended_at: string | null
  timeline: {
    article_id: number
    title: string
    publisher: string
    url: string
    published_at: string
  }[]
  impact: ImpactEdge[]
  priced_in_caveat: string
  history: History
  disclaimer: string
}

export interface Indicator {
  name: string
  title: string
  period: number | null
  value: number | null
  unit: string
  meaning: string
  limits: string
  glossary_key: string
  glossary_title: string
  reading: string
}
export interface StockPage extends Meta {
  symbol: string
  name: string
  type: string
  sector: string | null
  status: 'ok' | 'unavailable'
  summary: {
    available: boolean
    last_close?: number
    as_of?: string
    change_1d_pct?: number | null
    change_5d_pct?: number | null
    change_20d_pct?: number | null
    typical_daily_move_pct?: number | null
  }
  chart: { date: string; close: number }[]
  news: { id: number; title: string; publisher: string; url: string; published_at: string }[]
  events: { id: number; type: string; type_label: string; title: string; status: string }[]
  indicators: Indicator[]
  fundamentals: {
    as_of: string
    source: string
    pe_ratio: number | null
    market_cap: number | null
    dividend_yield_pct: number | null
    week52_high: number | null
    week52_low: number | null
  } | null
  risk_notes: string[]
  disclaimer: string
}

export interface PositionSize {
  risk_amount: number
  per_share_risk: number | null
  max_shares: number | null
  position_value: number | null
  position_pct_of_capital: number | null
  warnings: string[]
  formulas: Record<string, string>
  disclaimer: string
}

export interface PaperPosition {
  symbol: string
  name: string
  qty: number
  avg_price: number
  last_close: number | null
  market_value: number | null
  unrealised_pnl: number | null
  as_of: string | null
}
export interface PaperAccount {
  id: number
  name: string
  as_of: string | null
  starting_cash: number
  cash: number
  max_loss_pct: number
  total_value: number
  pnl: number
  pnl_pct: number
  positions: PaperPosition[]
  unpriced_symbols: string[]
  note: string
  disclaimer: string
}
export interface PaperTrade {
  id: number
  symbol: string
  name: string
  side: 'buy' | 'sell'
  qty: number
  price: number
  value: number
  executed_at: string
  price_as_of: string | null
  reason_note: string
  stop_loss_price: number | null
  risk_amount: number | null
}

export interface GlossaryTerm {
  key: string
  title: string
  plain_explanation: string
  example: string
  related_terms: string[]
}
