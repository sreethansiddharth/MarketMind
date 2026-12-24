import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { formatDateIST, formatNumber } from '../lib/format'
import { Card } from './Card'

interface ChartPanelProps {
  title: string
  data: { date: string; value: number }[]
  unit?: string
  markers?: { date: string; label: string }[]
  height?: number
}

/** Lightweight line chart: tooltips, no animation. Markers show where news appeared. */
export function ChartPanel({
  title,
  data,
  unit = '₹',
  markers = [],
  height = 260,
}: ChartPanelProps) {
  const dates = new Set(data.map((d) => d.date))
  const shown = markers.filter((m) => dates.has(m.date))
  return (
    <Card title={title}>
      {data.length === 0 ? (
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Chart data unavailable right now.
        </p>
      ) : (
        <div
          style={{ height }}
          role="img"
          aria-label={`${title}: line chart of ${data.length} daily values`}
        >
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={40} />
              <YAxis domain={['auto', 'auto']} tick={{ fontSize: 11 }} width={56} />
              <Tooltip
                formatter={(v: number) => [`${unit}${formatNumber(v)}`, title]}
                labelFormatter={(l: string) => formatDateIST(l)}
              />
              {shown.map((m) => (
                <ReferenceLine
                  key={m.date + m.label}
                  x={m.date}
                  stroke="#b45309"
                  strokeDasharray="4 3"
                />
              ))}
              <Line
                type="monotone"
                dataKey="value"
                stroke="#1d5fd1"
                dot={false}
                strokeWidth={2}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
      {shown.length > 0 && (
        <p className="mt-2 text-xs text-slate-600 dark:text-slate-400">
          News on: {shown.map((m) => `${formatDateIST(m.date)} (${m.label})`).join('; ')}
        </p>
      )}
    </Card>
  )
}
