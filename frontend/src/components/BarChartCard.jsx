import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

function CountTooltip({ active, label, payload }) {
  if (!active || !payload?.length) return null

  return (
    <div className="rounded-lg border border-slate-200 bg-white px-3 py-2 shadow-lg">
      <p className="font-semibold text-slate-900">{label}</p>
      <p className="mt-1 text-sm text-slate-600">Count: {payload[0].value}</p>
    </div>
  )
}

export default function BarChartCard({ stats }) {
  if (!stats) return null

  const data = Object.entries(stats.by_class || {}).map(([name, value]) => ({ name, value }))

  return (
    <article className="h-[400px] rounded-2xl border border-slate-200 bg-white p-6 shadow-[0_8px_24px_rgba(15,23,42,0.08)]">
      <h2 className="text-lg font-semibold text-slate-900">Sessions by Class</h2>
      <div className="h-[330px] pt-3">
        <ResponsiveContainer height="100%" width="100%">
          <BarChart data={data} margin={{ top: 20, right: 24, bottom: 46, left: 4 }}>
            <CartesianGrid horizontal stroke="#e2e8f0" strokeDasharray="3 3" vertical={false} />
            <XAxis angle={-30} axisLine={{ stroke: '#cbd5e1' }} dataKey="name" height={56} interval={0} textAnchor="end" tick={{ fill: '#64748b', fontSize: 12 }} tickLine={false} />
            <YAxis allowDecimals={false} axisLine={false} tick={{ fill: '#64748b', fontSize: 12 }} tickLine={false} />
            <Tooltip content={<CountTooltip />} cursor={{ fill: '#eff6ff' }} />
            <Bar dataKey="value" fill="#2563EB" maxBarSize={52} radius={[6, 6, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </article>
  )
}
