import { Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'

const COLORS = {
  Normal: '#22c55e',
  Threats: '#ef4444',
  'Device Faults & Anomalies': '#f59e0b',
}

function DistributionTooltip({ active, payload, total }) {
  if (!active || !payload?.length) return null

  const item = payload[0].payload
  const percentage = total > 0 ? ((item.value / total) * 100).toFixed(1) : '0.0'

  return (
    <div className="rounded-lg border border-slate-200 bg-white px-3 py-2 shadow-lg">
      <p className="font-semibold text-slate-900">{item.name}</p>
      <p className="mt-1 text-sm text-slate-600">Count: {item.value}</p>
      <p className="text-sm text-slate-600">Percentage: {percentage}%</p>
    </div>
  )
}

function DistributionLegend({ payload }) {
  return (
    <ul className="flex flex-wrap justify-center gap-x-5 gap-y-2 pt-2 text-sm font-medium text-slate-700">
      {payload?.map((item) => (
        <li className="flex items-center gap-2" key={item.value}>
          <span aria-hidden="true" className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: item.color }} />
          {item.value}
        </li>
      ))}
    </ul>
  )
}

export default function PieChartCard({ stats }) {
  if (!stats) return null

  const deviceFaultsAndAnomalies = Math.max(0, (stats.anomalous_count || 0) - (stats.threat_count || 0))
  const data = [
    { name: 'Normal', value: stats.normal_count || 0 },
    { name: 'Threats', value: stats.threat_count || 0 },
    { name: 'Device Faults & Anomalies', value: deviceFaultsAndAnomalies },
  ]
  const total = data.reduce((sum, item) => sum + item.value, 0)

  return (
    <article className="h-[400px] rounded-2xl border border-slate-200 bg-white p-6 shadow-[0_8px_24px_rgba(15,23,42,0.08)]">
      <h2 className="text-lg font-semibold text-slate-900">Session Distribution</h2>
      <div className="h-[330px] pt-3">
        <ResponsiveContainer height="100%" width="100%">
          <PieChart margin={{ top: 8, right: 16, bottom: 16, left: 16 }}>
            <Pie cx="50%" cy="46%" data={data} dataKey="value" innerRadius={58} nameKey="name" outerRadius={96} paddingAngle={3} stroke="none">
              {data.map((entry) => <Cell fill={COLORS[entry.name]} key={entry.name} />)}
            </Pie>
            <Tooltip content={<DistributionTooltip total={total} />} />
            <Legend content={<DistributionLegend />} />
          </PieChart>
        </ResponsiveContainer>
      </div>
    </article>
  )
}
