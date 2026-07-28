import { useNavigate } from 'react-router-dom'
import { formatIndianDateTime } from '../utils/date.js'

export default function LatestSessionsTable({ sessions }) {
  const navigate = useNavigate()

  if (sessions.length === 0) {
    return <p className="py-6 text-center text-sm text-slate-500">No sessions found.</p>
  }

  return (
    <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-[0_8px_24px_rgba(15,23,42,0.06)]">
      <table className="min-w-full text-left text-sm">
        <thead className="bg-slate-50 text-slate-600">
          <tr>
            <th className="px-4 py-3 font-semibold" scope="col">Session ID</th>
            <th className="px-4 py-3 font-semibold" scope="col">Class</th>
            <th className="px-4 py-3 font-semibold" scope="col">Threat</th>
            <th className="px-4 py-3 font-semibold" scope="col">Timestamp (IST)</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100 text-slate-700">
          {sessions.map((session) => (
            <tr className="cursor-pointer transition hover:bg-indigo-50" key={session.id} onClick={() => navigate(`/sessions/${session.id}`)}>
              <td className="px-4 py-3 font-medium text-slate-900">#{session.id}</td>
              <td className="px-4 py-3">{session.predicted_class}</td>
              <td className="px-4 py-3">
                <span className={session.is_threat ? 'font-medium text-red-700' : 'font-medium text-emerald-700'}>
                  {session.is_threat ? 'Threat' : 'Normal'}
                </span>
              </td>
              <td className="whitespace-nowrap px-4 py-3">{formatIndianDateTime(session.created_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
