import { Link } from 'react-router-dom'
import { Card, Disclaimer } from '../../components'

const LIMITS = [
  [
    'It cannot predict prices.',
    'Nobody can reliably say what a price will do next. MarketMind shows history and cause-and-effect explanations, not forecasts.',
  ],
  [
    'It cannot tell you what to buy or sell.',
    'MarketMind gives no personal advice and never recommends an investment or an amount to invest. A SEBI-registered adviser can look at your whole situation.',
  ],
  [
    'It cannot tell if news is already priced in.',
    'Prices often move before or at the moment news is published. A headline that sounds important may have changed nothing.',
  ],
  [
    'Its past examples are few and hand-picked.',
    'Historical reactions are based on a small list of dated events, always shown with their sample size. Fewer than 5 episodes are hidden as too few to say anything.',
  ],
  [
    'Its tags and sentiment can be wrong.',
    'Tags come from keyword rules and sentiment from a computer model. Both misread sarcasm, context and complicated stories. Treat them as hints.',
  ],
  [
    'Its data is not real-time.',
    'Prices come from a free, unofficial source, shown as daily closes with their date. They can be delayed, revised or missing, and when data is missing the app says so instead of guessing.',
  ],
  [
    'Paper trading is not real trading.',
    'Practice fills use the last daily close with no real-world delays, partial fills or nerves. Real results are usually harder.',
  ],
  [
    'It does not know your situation.',
    'Your income, goals, debts and time horizon matter far more than any single news event.',
  ],
] as const

export function LimitsPage() {
  return (
    <>
      <h1 className="text-2xl font-bold">What MarketMind can’t tell you</h1>
      <Disclaimer />
      <div className="space-y-3">
        {LIMITS.map(([title, body]) => (
          <Card key={title} title={title}>
            <p className="text-sm">{body}</p>
          </Card>
        ))}
      </div>
      <p className="text-sm">
        Back to the <Link to="/learn">glossary</Link>.
      </p>
    </>
  )
}
