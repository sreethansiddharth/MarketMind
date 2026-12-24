import type { ImpactEdge } from '../api/types'
import { DirectionBadge } from './DirectionBadge'
import { Term } from './Term'

interface ImpactMapProps {
  eventLabel: string
  edges: ImpactEdge[]
  pricedInCaveat?: string
}

/** Event → market/sector table. Every edge shows WHY and links to a source. */
export function ImpactMap({ eventLabel, edges, pricedInCaveat }: ImpactMapProps) {
  if (edges.length === 0) {
    return (
      <p className="text-sm text-slate-600 dark:text-slate-400">
        No curated impact rules exist for this kind of event yet, so MarketMind does not guess.
      </p>
    )
  }
  return (
    <div>
      <p className="mb-2 text-sm text-slate-700 dark:text-slate-300">
        Typical links from <strong>{eventLabel}</strong> to markets and sectors. These are curated
        explanations of usual cause and effect (<Term k="impact_map">what is an impact map?</Term>),
        not predictions.
      </p>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm" aria-label="Impact map">
          <thead>
            <tr className="border-b border-slate-200 text-xs uppercase text-slate-600 dark:border-slate-700 dark:text-slate-400">
              <th className="py-1 pr-3">Market / sector</th>
              <th className="py-1 pr-3">Usual direction</th>
              <th className="py-1 pr-3">Why</th>
              <th className="py-1">Source</th>
            </tr>
          </thead>
          <tbody>
            {edges.map((e) => (
              <tr
                key={e.target}
                className="border-b border-slate-100 align-top dark:border-slate-800"
              >
                <td className="py-2 pr-3 font-medium">{e.label}</td>
                <td className="py-2 pr-3">
                  <DirectionBadge direction={e.direction} />
                </td>
                <td className="py-2 pr-3">{e.rationale}</td>
                <td className="py-2">
                  <a href={e.source_url} target="_blank" rel="noopener noreferrer">
                    Reference
                  </a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {pricedInCaveat && (
        <p className="mt-2 text-xs text-slate-600 dark:text-slate-400">
          <Term k="priced_in">Priced in?</Term> {pricedInCaveat}
        </p>
      )}
    </div>
  )
}
