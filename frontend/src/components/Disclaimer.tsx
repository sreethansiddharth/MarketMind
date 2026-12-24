export const DISCLAIMER_TEXT =
  'Educational information only. Not investment advice. Consult a SEBI-registered adviser before investing.'

/** Required on every analysis page (event, stock, paper, risk). Do not remove or weaken. */
export function Disclaimer() {
  return (
    <p
      role="note"
      className="rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900 dark:border-amber-700 dark:bg-amber-950 dark:text-amber-100"
    >
      <span aria-hidden="true">ⓘ </span>
      {DISCLAIMER_TEXT}
    </p>
  )
}
