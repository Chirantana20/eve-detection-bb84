import { useEffect, useRef, useState } from 'react'
import { CircleCheck, Eye, EyeOff, Play, RotateCcw, ShieldAlert, ShieldCheck } from 'lucide-react'
import { runBB84Demo } from '../api/api.js'
import ErrorCard from '../components/ErrorCard.jsx'

const REVEAL_INTERVAL_MS = 180

function BasisPill({ basis }) {
  const isZ = basis === 'Z'
  return (
    <span
      className={`inline-flex h-6 w-6 items-center justify-center rounded-md text-xs font-semibold ${
        isZ ? 'bg-blue-50 text-blue-700' : 'bg-purple-50 text-purple-700'
      }`}
      title={isZ ? 'Rectilinear basis (+)' : 'Diagonal basis (×)'}
    >
      {isZ ? '+' : '×'}
    </span>
  )
}

function QubitRow({ qubit, evePresent }) {
  const rowClass = qubit.sifted
    ? qubit.mismatch
      ? 'bg-red-50/60'
      : 'bg-emerald-50/40'
    : 'opacity-50'

  return (
    <tr className={`${rowClass} animate-[fadeIn_0.25s_ease-out]`}>
      <td className="px-3 py-2 text-sm font-mono text-slate-500">{qubit.index}</td>
      <td className="px-3 py-2 text-center font-mono">{qubit.alice_bit}</td>
      <td className="px-3 py-2 text-center"><BasisPill basis={qubit.alice_basis} /></td>
      {evePresent && (
        <>
          <td className="px-3 py-2 text-center">
            {qubit.eve_basis ? <BasisPill basis={qubit.eve_basis} /> : '—'}
          </td>
          <td className="px-3 py-2 text-center font-mono text-red-700">{qubit.eve_bit}</td>
        </>
      )}
      <td className="px-3 py-2 text-center"><BasisPill basis={qubit.bob_basis} /></td>
      <td className="px-3 py-2 text-center font-mono">{qubit.bob_bit}</td>
      <td className="px-3 py-2 text-center">
        {qubit.sifted
          ? (qubit.mismatch
            ? <span className="text-xs font-semibold text-red-600">kept · error</span>
            : <span className="text-xs font-semibold text-emerald-600">kept</span>)
          : <span className="text-xs text-slate-400">discarded</span>}
      </td>
    </tr>
  )
}

function SummaryPanel({ result }) {
  const qberPct = (result.qber * 100).toFixed(1)
  const thresholdPct = (result.detection_threshold * 100).toFixed(0)

  return (
    <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-3">
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_8px_24px_rgba(15,23,42,0.06)]">
        <p className="text-sm font-medium text-slate-600">Sifted key length</p>
        <p className="mt-2 text-2xl font-semibold text-slate-900">{result.sifted_length} / {result.n_bits} bits</p>
      </div>
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_8px_24px_rgba(15,23,42,0.06)]">
        <p className="text-sm font-medium text-slate-600">QBER</p>
        <p className="mt-2 text-2xl font-semibold text-slate-900">{qberPct}%</p>
        <p className="mt-1 text-xs text-slate-400">flag threshold: {thresholdPct}%</p>
      </div>
      <div className={`rounded-2xl border p-5 shadow-[0_8px_24px_rgba(15,23,42,0.06)] ${
        result.eve_detected ? 'border-red-200 bg-red-50' : 'border-emerald-200 bg-emerald-50'
      }`}
      >
        <p className={`text-sm font-medium ${result.eve_detected ? 'text-red-700' : 'text-emerald-700'}`}>
          Channel verdict
        </p>
        <p className={`mt-2 flex items-center gap-2 text-xl font-semibold ${
          result.eve_detected ? 'text-red-800' : 'text-emerald-800'
        }`}
        >
          {result.eve_detected
            ? <><ShieldAlert size={22} aria-hidden="true" /> Eavesdropping detected</>
            : <><ShieldCheck size={22} aria-hidden="true" /> Channel looks clean</>}
        </p>
      </div>
    </div>
  )
}

function KeyStrip({ label, value }) {
  return (
    <div className="mt-4">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className="mt-1 break-all rounded-lg bg-slate-900 px-3 py-2 font-mono text-sm text-emerald-300">
        {value || '(empty — no bases matched)'}
      </p>
    </div>
  )
}

function BB84Demo() {
  const [nBits, setNBits] = useState(20)
  const [evePresent, setEvePresent] = useState(false)
  const [result, setResult] = useState(null)
  const [visibleCount, setVisibleCount] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const revealTimer = useRef(null)

  useEffect(() => () => window.clearInterval(revealTimer.current), [])

  async function handleRun() {
    window.clearInterval(revealTimer.current)
    setError('')
    setLoading(true)
    setResult(null)
    setVisibleCount(0)

    try {
      const data = await runBB84Demo({ nBits, evePresent })
      setResult(data)
      let count = 0
      revealTimer.current = window.setInterval(() => {
        count += 1
        setVisibleCount(count)
        if (count >= data.qubits.length) {
          window.clearInterval(revealTimer.current)
        }
      }, REVEAL_INTERVAL_MS)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  function handleReset() {
    window.clearInterval(revealTimer.current)
    setResult(null)
    setVisibleCount(0)
    setError('')
  }

  const isRevealing = result && visibleCount < result.qubits.length

  return (
    <section>
      <p className="eyebrow">Qualitative demo</p>
      <h1>Live BB84 Exchange</h1>
      <p className="page-intro">
        A real per-qubit Qiskit circuit simulation — Alice prepares a qubit, an optional Eve
        intercepts and resends it, and Bob measures it. This runs independently of the ML
        classification pipeline; it exists to show <em>why</em> intercept-resend leaves a
        statistical fingerprint (QBER) in the sifted key.
      </p>

      <div className="mt-6 flex flex-wrap items-end gap-6 rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_8px_24px_rgba(15,23,42,0.06)]">
        <label className="flex flex-col gap-1 text-sm font-medium text-slate-600">
          Qubits to send
          <input
            className="w-28 rounded-lg border border-slate-300 px-3 py-1.5 text-slate-900"
            max={48}
            min={4}
            onChange={(event) => setNBits(Number(event.target.value))}
            type="number"
            value={nBits}
          />
        </label>

        <button
          className={`flex items-center gap-2 rounded-lg border px-4 py-2 text-sm font-medium transition ${
            evePresent
              ? 'border-red-300 bg-red-50 text-red-700 hover:bg-red-100'
              : 'border-slate-300 bg-slate-50 text-slate-700 hover:bg-slate-100'
          }`}
          onClick={() => setEvePresent((value) => !value)}
          type="button"
        >
          {evePresent ? <Eye aria-hidden="true" size={18} /> : <EyeOff aria-hidden="true" size={18} />}
          Eve {evePresent ? 'present' : 'absent'}
        </button>

        <button
          className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-blue-700 disabled:opacity-50"
          disabled={loading}
          onClick={handleRun}
          type="button"
        >
          <Play aria-hidden="true" size={18} />
          {loading ? 'Running…' : 'Run exchange'}
        </button>

        {result && (
          <button
            className="flex items-center gap-2 rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-50"
            onClick={handleReset}
            type="button"
          >
            <RotateCcw aria-hidden="true" size={16} />
            Clear
          </button>
        )}
      </div>

      {error && <div className="mt-6"><ErrorCard message={error} onRetry={handleRun} /></div>}

      {result && (
        <>
          <div className="mt-6 overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-[0_8px_24px_rgba(15,23,42,0.06)]">
            <table className="w-full text-left">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-3 py-2">#</th>
                  <th className="px-3 py-2 text-center">Alice bit</th>
                  <th className="px-3 py-2 text-center">Alice basis</th>
                  {evePresent && (
                    <>
                      <th className="px-3 py-2 text-center">Eve basis</th>
                      <th className="px-3 py-2 text-center">Eve bit</th>
                    </>
                  )}
                  <th className="px-3 py-2 text-center">Bob basis</th>
                  <th className="px-3 py-2 text-center">Bob bit</th>
                  <th className="px-3 py-2 text-center">Sifting</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {result.qubits.slice(0, visibleCount).map((qubit) => (
                  <QubitRow evePresent={evePresent} key={qubit.index} qubit={qubit} />
                ))}
              </tbody>
            </table>
            {isRevealing && (
              <p className="border-t border-slate-100 px-3 py-2 text-xs text-slate-400">
                Sending qubit {visibleCount} of {result.qubits.length}…
              </p>
            )}
          </div>

          {!isRevealing && (
            <>
              <SummaryPanel result={result} />
              <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_8px_24px_rgba(15,23,42,0.06)]">
                  <p className="flex items-center gap-2 text-sm font-medium text-slate-600">
                    <CircleCheck aria-hidden="true" className="text-blue-600" size={16} /> Alice's sifted key
                  </p>
                  <KeyStrip label="Alice" value={result.alice_key} />
                </div>
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_8px_24px_rgba(15,23,42,0.06)]">
                  <p className="flex items-center gap-2 text-sm font-medium text-slate-600">
                    <CircleCheck aria-hidden="true" className="text-blue-600" size={16} /> Bob's sifted key
                  </p>
                  <KeyStrip label="Bob" value={result.bob_key} />
                </div>
              </div>
            </>
          )}
        </>
      )}
    </section>
  )
}

export default BB84Demo
