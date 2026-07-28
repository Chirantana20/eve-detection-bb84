import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Search } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { getSessions } from '../api/api.js'
import ErrorCard from '../components/ErrorCard.jsx'
import LoadingSkeleton from '../components/LoadingSkeleton.jsx'
import { formatIndianDateTime } from '../utils/date.js'

const FILTERS = [
  { id: 'all', label: 'All Sessions' },
  { id: 'threat', label: 'Threats' },
  { id: 'normal', label: 'Normal' },
  { id: 'device-fault', label: 'Device Faults' },
]

function Sessions() {
  const navigate = useNavigate()
  const [sessions, setSessions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState('all')
  const hasLoadedSessions = useRef(false)

  const loadSessions = useCallback(async () => {
    if (!hasLoadedSessions.current) setLoading(true)

    try {
      const data = await getSessions()
      setSessions(data.items)
      hasLoadedSessions.current = true
      setError('')
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    async function fetchSessions() {
      await loadSessions()
    }

    fetchSessions()
  }, [loadSessions])

  const visibleSessions = useMemo(() => sessions
    .filter((session) => String(session.id).includes(search.trim()))
    .filter((session) => {
      if (filter === 'threat') return session.is_threat
      if (filter === 'normal') return !session.is_anomalous && !session.is_threat
      if (filter === 'device-fault') return session.is_anomalous && !session.is_threat
      return true
    })
    .sort((first, second) => new Date(second.created_at) - new Date(first.created_at)), [filter, search, sessions])

  function openSession(sessionId) {
    navigate(`/sessions/${sessionId}`)
  }

  function handleRowKeyDown(event, sessionId) {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault()
      openSession(sessionId)
    }
  }

  return (
    <section>
      <p className="eyebrow">Session history</p>
      <h1>Sessions</h1>
      <p className="page-intro">Search and review the latest scored quantum key distribution sessions.</p>

      {error && <div className="mt-6"><ErrorCard message={`${error} Previously loaded sessions remain visible when available.`} onRetry={loadSessions} /></div>}

      <div className="mt-8 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <label className="relative block max-w-md flex-1">
          <span className="sr-only">Search by Session ID</span>
          <Search aria-hidden="true" className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={18} />
          <input className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-10 pr-4 text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100" onChange={(event) => setSearch(event.target.value)} placeholder="Search by Session ID" type="search" value={search} />
        </label>

        <div aria-label="Session filters" className="flex flex-wrap gap-2">
          {FILTERS.map((option) => (
            <button className={`rounded-lg px-3 py-2 text-sm font-medium transition ${filter === option.id ? 'bg-indigo-600 text-white shadow-sm' : 'border border-slate-200 bg-white text-slate-700 hover:border-indigo-300 hover:text-indigo-700'}`} key={option.id} onClick={() => setFilter(option.id)} type="button">
              {option.label}
            </button>
          ))}
        </div>
      </div>

      {loading && sessions.length === 0 ? (
        <div className="mt-6 space-y-2"><LoadingSkeleton className="h-12" /><LoadingSkeleton className="h-14" /><LoadingSkeleton className="h-14" /><LoadingSkeleton className="h-14" /></div>
      ) : visibleSessions.length === 0 ? (
        <p className="mt-8 text-slate-600">No sessions found.</p>
      ) : (
        <div className="mt-6 max-h-[560px] overflow-auto rounded-2xl border border-slate-200 bg-white shadow-[0_8px_24px_rgba(15,23,42,0.06)]">
          <table className="min-w-full text-left text-sm">
            <thead className="sticky top-0 z-10 bg-slate-50 text-slate-600 shadow-sm">
              <tr>
                <th className="px-4 py-3 font-semibold" scope="col">Session ID</th>
                <th className="px-4 py-3 font-semibold" scope="col">Predicted Class</th>
                <th className="px-4 py-3 font-semibold" scope="col">Threat</th>
                <th className="px-4 py-3 font-semibold" scope="col">Confidence</th>
                <th className="px-4 py-3 font-semibold" scope="col">Timestamp (IST)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-700">
              {visibleSessions.map((session) => (
                <tr className="cursor-pointer transition hover:bg-indigo-50 focus:bg-indigo-50 focus:outline-none" key={session.id} onClick={() => openSession(session.id)} onKeyDown={(event) => handleRowKeyDown(event, session.id)} role="link" tabIndex={0}>
                  <td className="whitespace-nowrap px-4 py-3 font-medium text-slate-900">#{session.id}</td>
                  <td className="whitespace-nowrap px-4 py-3"><span className="rounded-full bg-indigo-50 px-2.5 py-1 font-medium text-indigo-700">{session.predicted_class}</span></td>
                  <td className="whitespace-nowrap px-4 py-3"><span className={session.is_threat ? 'rounded-full bg-red-50 px-2.5 py-1 font-medium text-red-700' : 'rounded-full bg-emerald-50 px-2.5 py-1 font-medium text-emerald-700'}>{session.is_threat ? 'Threat' : 'Normal'}</span></td>
                  <td className="whitespace-nowrap px-4 py-3">{Number.isFinite(session.confidence) ? `${(session.confidence * 100).toFixed(1)}%` : 'Unavailable'}</td>
                  <td className="whitespace-nowrap px-4 py-3">{formatIndianDateTime(session.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

export default Sessions
