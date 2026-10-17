import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import type { AsyncState } from '../api/client'
import type { GlossaryTerm, History, HistoryStudy, ImpactEdge } from '../api/types'
import {
  AsyncView,
  DataAge,
  Disclaimer,
  DISCLAIMER_TEXT,
  HistoricalPanel,
  ImpactMap,
  StatTile,
  Term,
  WarningBanner,
} from '.'
import { GlossaryContext } from './Term'

const study = (over: Partial<HistoryStudy> = {}): HistoryStudy => ({
  target: 'airlines',
  label: 'Airlines',
  horizon_days: 5,
  n_episodes: 8,
  too_few: false,
  median_return_pct: -2.5,
  pct_positive: 25,
  min_return_pct: -9,
  max_return_pct: 3,
  episodes: [
    {
      event_date: '2022-02-24',
      start: '2022-02-25',
      end: '2022-03-04',
      return_pct: -4.1,
      label: 'Russia invades Ukraine',
    },
  ],
  message: 'Based on 8 past episodes. Past reactions do not predict future moves.',
  computed_at: '2025-06-30T00:00:00Z',
  method_version: 'v1',
  ...over,
})
const history = (studies: HistoryStudy[]): History => ({
  as_of: '2025-06-30T00:00:00Z',
  event_type: 'oil_spike',
  description: null,
  note: 'Picked because oil rose.',
  method: 'Return from the close of the first trading day AFTER the event date.',
  limits: 'Past reactions do not predict future moves.',
  status: studies.length ? 'ok' : 'not_computed',
  studies,
})

describe('Disclaimer', () => {
  it('shows the required wording exactly', () => {
    render(<Disclaimer />)
    expect(screen.getByRole('note')).toHaveTextContent(
      'Educational information only. Not investment advice. Consult a SEBI-registered adviser before investing.',
    )
    expect(DISCLAIMER_TEXT).toContain('SEBI-registered')
  })
})

describe('WarningBanner', () => {
  it('uses alert role for errors and status for warnings', () => {
    const { rerender } = render(<WarningBanner tone="error">Bad</WarningBanner>)
    expect(screen.getByRole('alert')).toHaveTextContent('Bad')
    rerender(<WarningBanner>Careful</WarningBanner>)
    expect(screen.getByRole('status')).toHaveTextContent('Careful')
  })
})

describe('DataAge', () => {
  it('labels freshness and delay, never real-time', () => {
    render(<DataAge asOf="2025-10-15T10:00:00Z" delayMinutes={15} source="yfinance" />)
    const el = screen.getByText(/As of/)
    expect(el).toHaveTextContent('IST')
    expect(el).toHaveTextContent('delayed by at least 15 minutes')
    expect(el.textContent?.toLowerCase()).not.toContain('real-time')
  })
  it('says data is unavailable when there is no timestamp', () => {
    render(<DataAge asOf={null} />)
    expect(screen.getByText('Data unavailable right now.')).toBeInTheDocument()
  })
})

describe('StatTile', () => {
  it('shows arrow, sign and words for a fall', () => {
    render(<StatTile label="NIFTY" value="24,000 pts" changePct={-0.5} />)
    expect(screen.getByLabelText(/down −0.50%/)).toBeInTheDocument()
    expect(screen.getByText(/down vs previous close/)).toBeInTheDocument()
  })
  it('shows an unavailable message instead of a blank', () => {
    render(<StatTile label="Gold" value={null} />)
    expect(screen.getByText('Data unavailable right now')).toBeInTheDocument()
  })
})

describe('HistoricalPanel', () => {
  it('shows sample size, range, dates and the limits sentence', async () => {
    render(
      <MemoryRouter>
        <HistoricalPanel history={history([study()])} horizon={5} />
      </MemoryRouter>,
    )
    expect(screen.getByText(/= 8/)).toBeInTheDocument()
    expect(screen.getByText('−9.00% to +3.00%')).toBeInTheDocument()
    expect(screen.getByText('25% rose')).toBeInTheDocument()
    await userEvent.click(screen.getByText('Show dates'))
    expect(screen.getByText(/Russia invades Ukraine/)).toBeInTheDocument()
    expect(
      screen.getAllByText('Past reactions do not predict future moves.').length,
    ).toBeGreaterThan(0)
  })
  it('hides statistics when there are too few episodes', () => {
    render(
      <MemoryRouter>
        <HistoricalPanel
          history={history([
            study({
              n_episodes: 3,
              too_few: true,
              median_return_pct: null,
              pct_positive: null,
              min_return_pct: null,
              max_return_pct: null,
            }),
          ])}
          horizon={5}
        />
      </MemoryRouter>,
    )
    expect(screen.getByText('Too few past episodes to say anything useful.')).toBeInTheDocument()
    expect(screen.queryByText(/% rose/)).not.toBeInTheDocument()
    expect(screen.getByText(/= 3/)).toBeInTheDocument()
  })
  it('does not invent numbers when nothing is computed', () => {
    render(
      <MemoryRouter>
        <HistoricalPanel history={history([])} horizon={5} />
      </MemoryRouter>,
    )
    expect(screen.getByText(/have not been computed yet/)).toBeInTheDocument()
  })
})

describe('ImpactMap', () => {
  const edge: ImpactEdge = {
    target: 'airlines',
    label: 'Airlines',
    direction: 'down',
    direction_label: '▼ down',
    rationale: 'Jet fuel is a large cost.',
    source_url: 'https://www.iata.org/',
  }
  it('shows rationale, a source and direction with an arrow and a word', () => {
    render(
      <MemoryRouter>
        <ImpactMap
          eventLabel="Oil move"
          edges={[edge]}
          pricedInCaveat="May already be priced in."
        />
      </MemoryRouter>,
    )
    expect(screen.getByText('Jet fuel is a large cost.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Reference' })).toHaveAttribute(
      'href',
      'https://www.iata.org/',
    )
    expect(screen.getByText('Down')).toBeInTheDocument()
    expect(screen.getByText(/May already be priced in/)).toBeInTheDocument()
  })
  it('says so when no rules exist', () => {
    render(
      <MemoryRouter>
        <ImpactMap eventLabel="X" edges={[]} />
      </MemoryRouter>,
    )
    expect(screen.getByText(/does not guess/)).toBeInTheDocument()
  })
})

describe('Term', () => {
  const glossary: Record<string, GlossaryTerm> = {
    stop_loss: {
      key: 'stop_loss',
      title: 'Stop-loss',
      plain_explanation: 'A price at which you sell to limit a loss.',
      example: 'x',
      related_terms: [],
    },
  }
  it('reveals a plain-language definition and glossary link on focus', async () => {
    render(
      <MemoryRouter>
        <GlossaryContext.Provider value={glossary}>
          <Term k="stop_loss">stop-loss</Term>
        </GlossaryContext.Provider>
      </MemoryRouter>,
    )
    await userEvent.tab()
    expect(screen.getByRole('tooltip')).toHaveTextContent(
      'A price at which you sell to limit a loss.',
    )
    expect(screen.getByRole('link', { name: 'Open in glossary' })).toHaveAttribute(
      'href',
      '/learn#stop_loss',
    )
  })
  it('falls back to plain text if the term is unknown', () => {
    render(
      <MemoryRouter>
        <Term k="nope">plain</Term>
      </MemoryRouter>,
    )
    expect(screen.getByText('plain')).toBeInTheDocument()
  })
})

describe('AsyncView', () => {
  const base: AsyncState<string[]> = { data: null, error: null, loading: false, reload: () => {} }
  it('shows loading, error and empty states', () => {
    const { rerender } = render(
      <AsyncView state={{ ...base, loading: true }} what="news">
        {() => null}
      </AsyncView>,
    )
    expect(screen.getByRole('status')).toHaveTextContent('Loading news')
    rerender(
      <AsyncView
        state={{ ...base, error: Object.assign(new Error('boom'), { status: 500, code: 'x' }) }}
        what="news"
      >
        {() => null}
      </AsyncView>,
    )
    expect(screen.getByRole('alert')).toHaveTextContent('News is unavailable right now. boom')
    rerender(
      <AsyncView
        state={{ ...base, data: [] }}
        what="news"
        empty={(d) => d.length === 0}
        emptyMessage="Nothing yet."
      >
        {() => null}
      </AsyncView>,
    )
    expect(screen.getByText('Nothing yet.')).toBeInTheDocument()
  })
})
