import { expect, test } from '@playwright/test'

// The API is mocked so the smoke test is deterministic and needs no backend or network.
const NOW = '2025-10-15T10:00:00Z'
const DISCLAIMER =
  'Educational information only. Not investment advice. Consult a SEBI-registered adviser before investing.'

const overview = {
  as_of: NOW,
  data_source: 'yfinance',
  delay_minutes: 15,
  delay_note: 'Unofficial data source: not real-time exchange quotes.',
  items: ['NIFTY', 'SENSEX', 'INDIAVIX', 'BRENT', 'GOLD', 'USDINR'].map((symbol) => ({
    symbol,
    name: symbol,
    type: 'index',
    status: 'ok',
    value: 100,
    prev_value: 99,
    change_pct: 1.01,
    value_date: '2025-10-15',
    fetched_at: NOW,
  })),
  rate_context: {
    label: 'RBI repo rate',
    glossary_key: 'repo_rate',
    source_url: 'https://www.rbi.org.in/',
    status: 'unavailable',
    value_pct: null,
    as_of: null,
    note: 'Not configured.',
  },
}
const eventItem = {
  id: 1,
  type: 'oil_spike',
  type_label: 'Oil move',
  title: 'Brent crude surges on supply fears',
  status: 'ongoing',
  started_at: NOW,
  ended_at: NOW,
  article_count: 2,
  publisher_count: 2,
}
const study = (target: string, label: string, n: number) => ({
  target,
  label,
  horizon_days: 5,
  n_episodes: n,
  too_few: n < 5,
  median_return_pct: n < 5 ? null : -2.5,
  pct_positive: n < 5 ? null : 25,
  min_return_pct: n < 5 ? null : -9,
  max_return_pct: n < 5 ? null : 3,
  episodes: [],
  message: 'x',
  computed_at: NOW,
  method_version: 'v1',
})
const eventDetail = {
  as_of: NOW,
  ...eventItem,
  summary: '2 articles tagged Oil move.',
  timeline: [
    {
      article_id: 1,
      title: 'Brent surges',
      publisher: 'example.com',
      url: 'https://example.com/a',
      published_at: NOW,
    },
  ],
  impact: [
    {
      target: 'airlines',
      label: 'Airlines',
      direction: 'down',
      direction_label: '▼ down',
      rationale: 'Jet fuel is a large cost.',
      source_url: 'https://www.iata.org/',
    },
  ],
  priced_in_caveat: 'May already be priced in.',
  history: {
    as_of: NOW,
    event_type: 'oil_spike',
    description: null,
    note: 'Picked because oil rose.',
    method: 'Return from the first trading day after the event.',
    limits: 'Past reactions do not predict future moves.',
    status: 'ok',
    studies: [study('airlines', 'Airlines', 8), study('nifty50', 'NIFTY 50', 3)],
  },
  disclaimer: DISCLAIMER,
}

test('dashboard → event → impact map and sample size', async ({ page }) => {
  await page.route('**/api/v1/**', (route) => {
    const path = new URL(route.request().url()).pathname.replace('/api/v1', '')
    const body =
      path === '/market/overview'
        ? overview
        : path === '/events'
          ? { as_of: NOW, items: [eventItem] }
          : path === '/events/1'
            ? eventDetail
            : path === '/news'
              ? { as_of: NOW, count: 0, items: [] }
              : path === '/glossary'
                ? {
                    items: [
                      {
                        key: 'sample_size',
                        title: 'Sample size',
                        plain_explanation: 'How many past cases.',
                        example: 'x',
                        related_terms: [],
                      },
                    ],
                  }
                : {}
    return route.fulfill({ json: body })
  })

  await page.goto('/')
  await expect(page.getByText(/As of .* IST/).first()).toBeVisible()
  await page.getByRole('link', { name: 'Brent crude surges on supply fears' }).first().click()

  await expect(
    page.getByRole('heading', { name: 'Brent crude surges on supply fears' }),
  ).toBeVisible()
  await expect(page.getByRole('table', { name: 'Impact map' })).toContainText(
    'Jet fuel is a large cost.',
  )
  await expect(page.getByRole('table', { name: 'Historical reactions' })).toContainText('= 8')
  await expect(page.getByText('Too few past episodes to say anything useful.')).toBeVisible()
  await expect(page.getByText(DISCLAIMER)).toBeVisible()
  await expect(page.getByText('Past reactions do not predict future moves.').first()).toBeVisible()
})
