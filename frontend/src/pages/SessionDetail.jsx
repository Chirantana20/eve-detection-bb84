import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getSession } from '../api/api.js'
import ErrorCard from '../components/ErrorCard.jsx'
import LoadingSkeleton from '../components/LoadingSkeleton.jsx'
import { formatIndianDateTime } from '../utils/date.js'

function DetailSkeleton() {
  return (
    <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
      {Array.from({ length: 5 }, (_, index) => <LoadingSkeleton className="h-32" key={index} />)}
    </div>
  )
}

function SessionDetail() {
  const { id } = useParams()
  const [session, setSession] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notFound, setNotFound] = useState(false)
  const loadedSessionId = useRef(null)

  const loadSession = useCallback(async () => {
    if (!id) {
      setNotFound(true)
      setLoading(false)
      return
    }

    if (loadedSessionId.current !== id) {
      setSession(null)
      setLoading(true)
    }
    setError('')
    setNotFound(false)

    try {
      const data = await getSession(id)
      setSession(data)
      loadedSessionId.current = id
    } catch (requestError) {
      if (requestError.cause?.response?.status === 404) {
        setNotFound(true)
      } else {
        setError(requestError.message)
      }
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => {
    async function fetchSession() {
      await loadSession()
    }

    fetchSession()
  }, [loadSession])

  const features = session ? Object.entries(session.features ?? {}) : []
  const confidence = Number.isFinite(session?.confidence) ? Math.max(0, Math.min(100, session.confidence * 100)) : null

  return (
    <section>
      <p className="eyebrow">Session details</p>
      <h1>Session {id}</h1>

      {loading && !session && <DetailSkeleton />}
      {notFound && !loading && <p className="mt-8 text-slate-600">Session not found.</p>}
      {error && <div className="mt-6"><ErrorCard message={`${error} Previously loaded session data remains visible when available.`} onRetry={loadSession} /></div>}

      {session && (
        <>
          <dl className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_8px_24px_rgba(15,23,42,0.06)]"><dt className="text-sm font-medium text-slate-600">Session ID</dt><dd className="mt-2 text-xl font-semibold text-slate-900">#{session.id}</dd></div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_8px_24px_rgba(15,23,42,0.06)]"><dt className="text-sm font-medium text-slate-600">Predicted Class</dt><dd className="mt-3"><span className="rounded-full bg-indigo-50 px-3 py-1.5 text-sm font-semibold text-indigo-700">{session.predicted_class}</span></dd></div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_8px_24px_rgba(15,23,42,0.06)]"><dt className="text-sm font-medium text-slate-600">Threat Status</dt><dd className="mt-3"><span className={session.is_threat ? 'rounded-full bg-red-50 px-3 py-1.5 text-sm font-semibold text-red-700' : 'rounded-full bg-emerald-50 px-3 py-1.5 text-sm font-semibold text-emerald-700'}>{session.is_threat ? 'Threat Detected' : 'No Threat'}</span></dd></div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_8px_24px_rgba(15,23,42,0.06)]"><dt className="text-sm font-medium text-slate-600">Confidence</dt><dd className="mt-2 text-xl font-semibold text-slate-900">{confidence === null ? 'Unavailable' : `${confidence.toFixed(1)}%`}</dd><div aria-label="Confidence score" className="mt-3 h-2 overflow-hidden rounded-full bg-slate-100"><div className="h-full rounded-full bg-indigo-600 transition-all" style={{ width: `${confidence ?? 0}%` }} /></div></div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_8px_24px_rgba(15,23,42,0.06)]"><dt className="text-sm font-medium text-slate-600">Timestamp</dt><dd className="mt-2 text-base font-semibold leading-6 text-slate-900">{formatIndianDateTime(session.created_at)}</dd></div>
          </dl>

          {features.length > 0 && (
            <section className="mt-10">
              <h2 className="text-2xl font-semibold text-slate-900">Extracted Features</h2>
              <div className="mt-4 overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-[0_8px_24px_rgba(15,23,42,0.06)]">
                <table className="min-w-full text-left text-sm">
                  <thead className="bg-slate-50 text-slate-600"><tr><th className="px-4 py-3 font-semibold" scope="col">Feature</th><th className="px-4 py-3 font-semibold" scope="col">Value</th></tr></thead>
                  <tbody className="divide-y divide-slate-100 text-slate-700">
                    {features.map(([name, value]) => <tr key={name}><td className="px-4 py-3 font-medium text-slate-900">{name}</td><td className="px-4 py-3">{Number.isFinite(value) ? value.toFixed(2) : String(value)}</td></tr>)}
                  </tbody>
                </table>
              </div>
            </section>
          )}
        </>
      )}

      <Link className="back-link" to="/sessions">← Back to sessions</Link>
    </section>
  )
}

export default SessionDetail
