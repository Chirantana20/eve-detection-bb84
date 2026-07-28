import { RefreshCw, TriangleAlert } from 'lucide-react'

export default function ErrorCard({ message, onRetry }) {
  return (
    <section className="flex flex-col gap-4 rounded-2xl border border-amber-200 bg-amber-50 p-5 text-amber-950 shadow-sm sm:flex-row sm:items-center sm:justify-between" role="alert">
      <div className="flex gap-3">
        <TriangleAlert aria-hidden="true" className="mt-0.5 shrink-0 text-amber-600" size={22} />
        <div>
          <h2 className="font-semibold">Backend connection issue</h2>
          <p className="mt-1 text-sm text-amber-900">{message}</p>
        </div>
      </div>
      <button className="inline-flex items-center justify-center gap-2 rounded-lg bg-amber-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-amber-700 focus:outline-none focus:ring-2 focus:ring-amber-500 focus:ring-offset-2" onClick={onRetry} type="button">
        <RefreshCw aria-hidden="true" size={16} />
        Retry
      </button>
    </section>
  )
}
