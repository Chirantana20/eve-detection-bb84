import { useCallback, useEffect, useRef, useState } from 'react'
import { Activity, CircleCheck, Database, Server, ShieldCheck, TriangleAlert } from 'lucide-react'
import { getHealth, getSessions, getStats } from '../api/api.js'
import BarChartCard from '../components/BarChartCard.jsx'
import ErrorCard from '../components/ErrorCard.jsx'
import LatestSessionsTable from '../components/LatestSessionsTable.jsx'
import LoadingSkeleton from '../components/LoadingSkeleton.jsx'
import PieChartCard from '../components/PieChartCard.jsx'
import { formatIndianDateTime } from '../utils/date.js'

function AnimatedCounter({ value }) {
  const [displayValue, setDisplayValue] = useState(typeof value === 'number' ? value : null)
  const previousValue = useRef(typeof value === 'number' ? value : 0)

  useEffect(() => {
    if (typeof value !== 'number') {
      return undefined
    }

    const startValue = previousValue.current
    const difference = value - startValue
    const duration = 500
    let animationFrame
    let startTime

    function animate(timestamp) {
      startTime ??= timestamp
      const progress = Math.min((timestamp - startTime) / duration, 1)
      const easedProgress = 1 - (1 - progress) ** 3
      setDisplayValue(Math.round(startValue + difference * easedProgress))

      if (progress < 1) {
        animationFrame = requestAnimationFrame(animate)
      } else {
        previousValue.current = value
      }
    }

    animationFrame = requestAnimationFrame(animate)
    return () => cancelAnimationFrame(animationFrame)
  }, [value])

  return typeof value === 'number' ? displayValue : 'Unavailable'
}

function SummaryCard({ label, value, icon: Icon, accentClass, iconClass }) {
  return (
    <article className="group relative min-h-36 overflow-hidden rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_8px_24px_rgba(15,23,42,0.08)] transition duration-200 hover:-translate-y-0.5 hover:shadow-[0_14px_32px_rgba(15,23,42,0.12)]">
      <div className={`absolute inset-x-0 top-0 h-1 ${accentClass}`} />
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-slate-600">{label}</p>
          <p className="mt-3 text-3xl font-semibold tracking-tight text-slate-900"><AnimatedCounter value={value} /></p>
        </div>
        <div className={`rounded-xl p-3 ${iconClass}`}><Icon aria-hidden="true" size={22} /></div>
      </div>
    </article>
  )
}

function DashboardSkeleton() {
  return (
    <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
      {Array.from({ length: 5 }, (_, index) => <LoadingSkeleton className="h-36" key={index} />)}
    </div>
  )
}

function Dashboard() {
  const [health, setHealth] = useState(null)
  const [stats, setStats] = useState(null)
  const [latestSessions, setLatestSessions] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [lastUpdated, setLastUpdated] = useState(null)
  const [hasData, setHasData] = useState(false)
  const hasLoadedData = useRef(false)
  const isMounted = useRef(false)
  const isRefreshing = useRef(false)

  const loadDashboard = useCallback(async () => {
    if (isRefreshing.current) return

    isRefreshing.current = true
    if (!hasLoadedData.current) {
      setLoading(true)
    }

    try {
      const [healthResult, statsResult, sessionsResult] = await Promise.allSettled([
        getHealth(),
        getStats(),
        getSessions({ limit: 5 }),
      ])

      if (!isMounted.current) return

      if (healthResult.status === 'fulfilled') {
        setHealth(healthResult.value)
      } else {
        setHealth(null)
      }

      if (statsResult.status === 'fulfilled') {
        setStats(statsResult.value)
        hasLoadedData.current = true
        setHasData(true)
      }

      if (sessionsResult.status === 'fulfilled') {
        setLatestSessions(sessionsResult.value.items)
        hasLoadedData.current = true
        setHasData(true)
      }

      const errors = [healthResult, statsResult, sessionsResult]
        .filter((result) => result.status === 'rejected')
        .map((result) => result.reason.message)

      setError(errors.join(' '))
      setLastUpdated(new Date())
      setLoading(false)
    } finally {
      isRefreshing.current = false
    }
  }, [])

  useEffect(() => {
    isMounted.current = true
    loadDashboard()
    const intervalId = window.setInterval(loadDashboard, 5000)

    return () => {
      isMounted.current = false
      window.clearInterval(intervalId)
    }
  }, [loadDashboard])

  const isBackendOnline = health?.status === 'ok'
  const cards = [
    { label: 'Total Sessions', value: stats?.total_sessions, icon: Database, accentClass: 'bg-blue-600', iconClass: 'bg-blue-50 text-blue-600' },
    { label: 'Threat Count', value: stats?.threat_count, icon: TriangleAlert, accentClass: 'bg-red-500', iconClass: 'bg-red-50 text-red-600' },
    { label: 'Normal Count', value: stats?.normal_count, icon: ShieldCheck, accentClass: 'bg-emerald-500', iconClass: 'bg-emerald-50 text-emerald-600' },
    { label: 'Anomalous Count', value: stats?.anomalous_count, icon: Activity, accentClass: 'bg-amber-500', iconClass: 'bg-amber-50 text-amber-600' },
  ]

  return (
    <section>
      <p className="eyebrow">Overview</p>
      <h1>Dashboard</h1>
      <p className="page-intro">Monitor quantum key distribution sessions and review their current status.</p>

      {loading && !hasData ? <DashboardSkeleton /> : (
        <>
          {error && <div className="mt-6"><ErrorCard message={`${error} Previously loaded data remains visible when available.`} onRetry={loadDashboard} /></div>}

          <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <article className="group relative min-h-36 overflow-hidden rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_8px_24px_rgba(15,23,42,0.08)] transition duration-200 hover:-translate-y-0.5 hover:shadow-[0_14px_32px_rgba(15,23,42,0.12)]">
              <div className={`absolute inset-x-0 top-0 h-1 ${isBackendOnline ? 'bg-emerald-500' : 'bg-red-500'}`} />
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-sm font-medium text-slate-600">Backend Status</p>
                  <p className={`mt-3 text-xl font-semibold ${isBackendOnline ? 'text-emerald-700' : 'text-red-700'}`}>{isBackendOnline ? 'Backend Online' : 'Backend Offline'}</p>
                </div>
                <div className={`rounded-xl p-3 ${isBackendOnline ? 'bg-emerald-50 text-emerald-600' : 'bg-red-50 text-red-600'}`}>
                  {isBackendOnline ? <CircleCheck aria-hidden="true" size={22} /> : <Server aria-hidden="true" size={22} />}
                </div>
              </div>
            </article>
            {cards.map((card) => <SummaryCard key={card.label} {...card} />)}
          </div>

          <div className="mt-8 flex items-center justify-between gap-4">
            <p className="text-sm text-slate-500">Last Updated: <span className="font-medium text-slate-700">{lastUpdated ? formatIndianDateTime(lastUpdated) : '—'}</span></p>
          </div>

          <div className="mt-3 grid grid-cols-1 gap-6 lg:grid-cols-2">
            <PieChartCard stats={stats} />
            <BarChartCard stats={stats} />
          </div>

          <section className="mt-8">
            <h2 className="text-xl font-semibold text-slate-900">Latest Sessions</h2>
            <div className="mt-4"><LatestSessionsTable sessions={latestSessions} /></div>
          </section>

          <footer className="mt-8 border-t border-slate-200 pt-4 text-sm text-slate-500">
            Last Updated: {lastUpdated ? formatIndianDateTime(lastUpdated) : '—'}
          </footer>
        </>
      )}
    </section>
  )
}

export default Dashboard
