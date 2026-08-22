import React, { useState } from "react";
import {
  ShieldAlert,
  ShieldCheck,
  Wrench,
  ChevronRight,
  ArrowRight,
} from "lucide-react";

/* ------------------------------------------------------------------ */
/*  Shared visual primitives for the diagrams                          */
/* ------------------------------------------------------------------ */

const COLORS = {
  ok: "#4f46e5", // indigo — normal / correct
  bad: "#e11d48", // rose — error / anomaly
  neutral: "#94a3b8", // slate-400 — structure
  device: "#f59e0b", // amber — hardware element
};

function Node({ x, y, label, sub }) {
  return (
    <g>
      <rect
        x={x - 26}
        y={y - 16}
        width="52"
        height="32"
        rx="8"
        fill="white"
        stroke={COLORS.neutral}
        strokeWidth="1.5"
      />
      <text x={x} y={y - 1} textAnchor="middle" fontSize="10" fontWeight="600" fill="#1e293b">
        {label}
      </text>
      {sub && (
        <text x={x} y={y + 11} textAnchor="middle" fontSize="7" fill="#64748b">
          {sub}
        </text>
      )}
    </g>
  );
}

/* ------------------------------------------------------------------ */
/*  Per-fault diagrams — schematic, not photorealistic                 */
/* ------------------------------------------------------------------ */

function DiagramNormal() {
  return (
    <svg viewBox="0 0 300 150" className="w-full h-40">
      <Node x={40} y={75} label="Alice" />
      <line x1={66} y1={75} x2={230} y2={75} stroke={COLORS.neutral} strokeWidth="1.5" strokeDasharray="3 3" />
      <circle cx={148} cy={75} r={6} fill={COLORS.ok} />
      <Node x={260} y={75} label="Bob" />
      <text x={148} y={45} textAnchor="middle" fontSize="9" fill="#334155">basis: Z = Z</text>
      <path d="M138 63 l6 6 l10 -10" stroke={COLORS.ok} strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      <text x={148} y={112} textAnchor="middle" fontSize="8" fill="#64748b">bases match → clean bit, low noise</text>
    </svg>
  );
}

function DiagramGamma() {
  return (
    <svg viewBox="0 0 300 150" className="w-full h-40">
      <Node x={36} y={75} label="Alice" />
      <line x1={62} y1={75} x2={118} y2={75} stroke={COLORS.neutral} strokeWidth="1.5" strokeDasharray="3 3" />
      <circle cx={90} cy={75} r={5} fill={COLORS.ok} />
      <g>
        <circle cx={148} cy={75} r={20} fill="#fff1f2" stroke={COLORS.bad} strokeWidth="1.5" />
        <text x={148} y={72} textAnchor="middle" fontSize="9" fontWeight="700" fill={COLORS.bad}>Eve</text>
        <text x={148} y={83} textAnchor="middle" fontSize="6.5" fill={COLORS.bad}>measures</text>
      </g>
      <line x1={168} y1={75} x2={224} y2={75} stroke={COLORS.bad} strokeWidth="1.5" strokeDasharray="3 3" />
      <circle cx={196} cy={75} r={5} fill={COLORS.bad} />
      <Node x={260} y={75} label="Bob" />
      <text x={148} y={112} textAnchor="middle" fontSize="8" fill="#64748b">wrong-basis guess → resent photon carries an error</text>
      <text x={148} y={124} textAnchor="middle" fontSize="8" fill="#64748b">raises Z and X error rates together, equally</text>
    </svg>
  );
}

function DiagramStatePrep({ basis }) {
  const isZ = basis === "Z";
  const label0 = isZ ? "|0⟩" : "|+⟩";
  const label1 = isZ ? "|1⟩" : "|−⟩";
  return (
    <svg viewBox="0 0 300 150" className="w-full h-40">
      <circle cx={150} cy={75} r={45} fill="none" stroke={COLORS.neutral} strokeWidth="1" strokeDasharray="2 3" />
      <defs>
        <marker id="arrow-ok" markerWidth="6" markerHeight="6" refX="3" refY="3" orient="auto">
          <path d="M0,0 L6,3 L0,6 Z" fill={COLORS.ok} />
        </marker>
        <marker id="arrow-bad" markerWidth="6" markerHeight="6" refX="3" refY="3" orient="auto">
          <path d="M0,0 L6,3 L0,6 Z" fill={COLORS.bad} />
        </marker>
      </defs>
      <line x1={150} y1={75} x2={150} y2={32} stroke={COLORS.ok} strokeWidth="2" markerEnd="url(#arrow-ok)" />
      <text x={150} y={22} textAnchor="middle" fontSize="10" fill={COLORS.ok}>{label0}</text>
      <line x1={150} y1={75} x2={150} y2={112} stroke={COLORS.bad} strokeWidth="2" markerEnd="url(#arrow-bad)" transform="rotate(12 150 75)" />
      <text x={168} y={128} textAnchor="middle" fontSize="10" fill={COLORS.bad}>{label1}</text>
      <path d="M 138 100 A 45 45 0 0 0 162 100" fill={COLORS.bad} opacity="0.12" />
      <text x={150} y={140} textAnchor="middle" fontSize="8" fill="#64748b">
        should be 180° apart — extinction error leaves residual overlap
      </text>
    </svg>
  );
}

function DiagramPhaseDrift({ state }) {
  return (
    <svg viewBox="0 0 300 150" className="w-full h-40">
      <circle cx={150} cy={75} r={45} fill="none" stroke={COLORS.neutral} strokeWidth="1" />
      <line x1={150} y1={75} x2={150} y2={30} stroke={COLORS.neutral} strokeWidth="1.5" strokeDasharray="3 3" />
      <text x={150} y={20} textAnchor="middle" fontSize="8" fill="#64748b">target phase</text>
      <defs>
        <marker id="arrow-bad2" markerWidth="6" markerHeight="6" refX="3" refY="3" orient="auto">
          <path d="M0,0 L6,3 L0,6 Z" fill={COLORS.bad} />
        </marker>
      </defs>
      <line x1={150} y1={75} x2={182} y2={40} stroke={COLORS.bad} strokeWidth="2.5" markerEnd="url(#arrow-bad2)" />
      <path d="M 150 45 A 30 30 0 0 1 176 51" fill="none" stroke={COLORS.bad} strokeWidth="1.5" />
      <text x={186} y={48} fontSize="9" fill={COLORS.bad}>Δθ</text>
      <text x={150} y={128} textAnchor="middle" fontSize="9" fill="#334155">only {state} drifts</text>
      <text x={150} y={140} textAnchor="middle" fontSize="8" fill="#64748b">the other X-basis state stays clean</text>
    </svg>
  );
}

function DiagramLambda() {
  const pulses = [
    { x: 70, r: 5 },
    { x: 130, r: 12 },
    { x: 190, r: 4 },
    { x: 250, r: 10 },
  ];
  return (
    <svg viewBox="0 0 300 150" className="w-full h-40">
      <line x1={30} y1={75} x2={280} y2={75} stroke={COLORS.neutral} strokeWidth="1" strokeDasharray="2 4" />
      <text x={30} y={68} fontSize="8" fill="#64748b">nominal power</text>
      {pulses.map((p, i) => (
        <circle key={i} cx={p.x} cy={75} r={p.r} fill={COLORS.device} opacity="0.85" />
      ))}
      <text x={150} y={124} textAnchor="middle" fontSize="8" fill="#64748b">
        laser power drifts pulse to pulse — signal & decoy shift together
      </text>
      <text x={150} y={136} textAnchor="middle" fontSize="8" fill="#64748b">
        no new errors, but click-count ratios shift
      </text>
    </svg>
  );
}

function DiagramPap() {
  return (
    <svg viewBox="0 0 300 150" className="w-full h-40">
      <line x1={30} y1={90} x2={280} y2={90} stroke={COLORS.neutral} strokeWidth="1" />
      <line x1={90} y1={90} x2={90} y2={40} stroke={COLORS.ok} strokeWidth="3" />
      <text x={90} y={32} textAnchor="middle" fontSize="8" fill={COLORS.ok}>real click</text>
      <line x1={112} y1={90} x2={112} y2={62} stroke={COLORS.bad} strokeWidth="2.5" />
      <text x={112} y={54} textAnchor="middle" fontSize="7.5" fill={COLORS.bad}>after-pulse</text>
      <path d="M95 44 C 100 30, 108 30, 110 45" fill="none" stroke={COLORS.bad} strokeWidth="1" strokeDasharray="2 2" />
      <text x={150} y={124} textAnchor="middle" fontSize="8" fill="#64748b">
        a trapped charge re-fires the same detector moments later
      </text>
      <text x={150} y={136} textAnchor="middle" fontSize="8" fill="#64748b">
        piles extra clicks onto already-common outcomes
      </text>
    </svg>
  );
}

function DiagramTauDt() {
  const pulseX = [60, 100, 140, 180, 220];
  return (
    <svg viewBox="0 0 300 150" className="w-full h-40">
      <line x1={30} y1={90} x2={260} y2={90} stroke={COLORS.neutral} strokeWidth="1" />
      {pulseX.map((x, i) => (
        <line
          key={i}
          x1={x}
          y1={90}
          x2={x}
          y2={i === 1 ? 78 : 50}
          stroke={i === 1 ? "#cbd5e1" : COLORS.ok}
          strokeWidth="2.5"
        />
      ))}
      <rect x={65} y={44} width="42" height="46" fill={COLORS.bad} opacity="0.1" />
      <text x={86} y={38} textAnchor="middle" fontSize="7.5" fill={COLORS.bad}>dead time</text>
      <text x={100} y={102} textAnchor="middle" fontSize="14" fill={COLORS.bad}>×</text>
      <text x={150} y={124} textAnchor="middle" fontSize="8" fill="#64748b">
        detector needs recovery time after a click
      </text>
      <text x={150} y={136} textAnchor="middle" fontSize="8" fill="#64748b">
        fast, bright signal pulses get missed more often
      </text>
    </svg>
  );
}

function DiagramDeltaEta() {
  return (
    <svg viewBox="0 0 300 150" className="w-full h-40">
      <g>
        <rect x={70} y={40} width="46" height="70" rx="8" fill="white" stroke={COLORS.ok} strokeWidth="1.5" />
        <text x={93} y={30} textAnchor="middle" fontSize="9" fontWeight="600" fill="#1e293b">Det0</text>
        {[0, 1, 2, 3].map((i) => (
          <rect key={i} x={78 + i * 8} y={95 - i * 14} width="5" height={10 + i * 14} fill={COLORS.ok} />
        ))}
      </g>
      <g>
        <rect x={184} y={40} width="46" height="70" rx="8" fill="white" stroke={COLORS.bad} strokeWidth="1.5" />
        <text x={207} y={30} textAnchor="middle" fontSize="9" fontWeight="600" fill="#1e293b">Det1</text>
        {[0, 1, 2, 3].map((i) => (
          <rect key={i} x={192 + i * 8} y={104 - i * 6} width="5" height={5 + i * 6} fill={COLORS.bad} opacity="0.8" />
        ))}
      </g>
      <text x={150} y={128} textAnchor="middle" fontSize="8" fill="#64748b">
        Det1 catches fewer of the photons that reach it
      </text>
      <text x={150} y={140} textAnchor="middle" fontSize="8" fill="#64748b">
        a consistent detector-to-detector click imbalance
      </text>
    </svg>
  );
}

/* ------------------------------------------------------------------ */
/*  Fault definitions                                                  */
/* ------------------------------------------------------------------ */

const FAULTS = [
  {
    id: "normal",
    label: "normal",
    title: "Clean channel",
    category: "normal",
    oneLiner: "No fault present — everything nominal.",
    explanation:
      "Alice sends single photons in a random state and Bob measures in a randomly chosen basis. When their bases happen to match, the bit comes through cleanly, with only tiny background noise from dark counts.",
    signature: ["qber_zbasis_combined and qber_xbasis_combined both near baseline", "all detector ratios near 1.0"],
    Diagram: DiagramNormal,
  },
  {
    id: "gamma",
    label: "gamma",
    title: "Intercept-resend attack",
    category: "threat",
    oneLiner: "An eavesdropper (Eve) is on the line.",
    explanation:
      "Eve intercepts a fraction of the photons, measures each one in a randomly guessed basis, then resends a new photon to Bob. Whenever she guesses the wrong basis, the resent photon carries the wrong information — silently raising the error rate.",
    signature: [
      "qber_zbasis_combined and qber_xbasis_combined rise together",
      "qber_zbasis_minus_xbasis stays near 0",
      "error_asymmetry features stay near 0",
    ],
    Diagram: DiagramGamma,
  },
  {
    id: "delta1",
    label: "delta1",
    title: "Z-basis state-prep error",
    category: "fault",
    oneLiner: "Alice's modulator doesn't fully separate the Z-basis states.",
    explanation:
      "The intensity modulator that prepares Z-basis bits doesn't fully extinguish the 'off' state, so the two Z-basis states end up closer together than they should be. Because the imperfection isn't symmetric between the two bit values, one drifts more than the other.",
    signature: [
      "qber_zbasis_combined rises, qber_xbasis stays flat",
      "error_asymmetry_zbasis is clearly nonzero",
    ],
    Diagram: () => <DiagramStatePrep basis="Z" />,
  },
  {
    id: "delta3",
    label: "delta3",
    title: "X-basis state-prep error",
    category: "fault",
    oneLiner: "Same fault as delta1, on the X-basis path.",
    explanation:
      "The mirror-image fault to delta1, but on the modulator path used for X-basis states — so it's the X-basis error rate that rises instead of Z, and roughly symmetrically between the two X states.",
    signature: [
      "qber_xbasis_combined rises, qber_zbasis stays flat",
      "error_asymmetry_xbasis stays near 0",
    ],
    Diagram: () => <DiagramStatePrep basis="X" />,
  },
  {
    id: "theta1",
    label: "theta1",
    title: "Phase drift on φ0X",
    category: "fault",
    oneLiner: "One specific X-basis state's phase is mis-set.",
    explanation:
      "The phase modulator that prepares the X-basis '0' state (φ0X) is slightly mis-voltaged, rotating that state away from its ideal phase. Only sessions where Alice happened to send that specific state show elevated errors.",
    signature: ["error_rate_phi0X_alice rises well above error_rate_phi1X_alice"],
    Diagram: () => <DiagramPhaseDrift state="φ0X" />,
  },
  {
    id: "theta2",
    label: "theta2",
    title: "Phase drift on φ1X",
    category: "fault",
    oneLiner: "The mirror fault to theta1, on the other X state.",
    explanation:
      "The same kind of phase-modulator drift as theta1, but affecting the X-basis '1' state (φ1X) instead — φ0X stays clean while φ1X's error rate rises.",
    signature: ["error_rate_phi1X_alice rises well above error_rate_phi0X_alice"],
    Diagram: () => <DiagramPhaseDrift state="φ1X" />,
  },
  {
    id: "lambda_",
    label: "lambda_",
    title: "Intensity fluctuation",
    category: "fault",
    oneLiner: "The laser's output power is drifting.",
    explanation:
      "The laser's output power drifts up or down from its calibrated setting. Signal and decoy pulses get brighter or dimmer together — that doesn't change the error rate at all, but it does uniformly shift signal-to-decoy click ratios, since gain responds nonlinearly to intensity.",
    signature: [
      "intensity_ratio_mean_all_state_pairs shifts away from baseline",
      "QBER features stay flat",
    ],
    Diagram: DiagramLambda,
  },
  {
    id: "Pap",
    label: "Pap",
    title: "Detector after-pulsing",
    category: "fault",
    oneLiner: "A detector 'echoes' its own real clicks.",
    explanation:
      "A detector that just fired can spontaneously re-click a few nanoseconds later, as a trapped charge releases — an echo of a real detection, not a real photon. These after-pulses pile onto whichever outcome already has the most genuine clicks.",
    signature: [
      "intensity_ratio_compression_factor rises (correct-detection ratios inflate)",
      "QBER stays flat",
    ],
    Diagram: DiagramPap,
  },
  {
    id: "tau_dt",
    label: "tau_dt",
    title: "Detector dead time",
    category: "fault",
    oneLiner: "Detectors can't keep up at high pulse rates.",
    explanation:
      "After a detector fires, it needs a brief recovery window before it can fire again. At high pulse rates, real photons that arrive during that blind window are simply missed — this disproportionately affects the brighter signal-intensity pulses.",
    signature: [
      "signal_to_decoy_count_compression goes strongly negative",
      "total_clicks_signal_intensity drops",
    ],
    Diagram: DiagramTauDt,
  },
  {
    id: "Delta_eta",
    label: "Delta_eta",
    title: "Detector efficiency mismatch",
    category: "fault",
    oneLiner: "One detector is less sensitive than the other.",
    explanation:
      "One single-photon detector (Det1) is manufactured or aligned less efficiently than its partner (Det0), so it detects a smaller fraction of the photons that reach it — a consistent, systematic imbalance rather than random noise.",
    signature: ["all four detector0_detector1_ratio_* features shift away from 1.0 together"],
    Diagram: DiagramDeltaEta,
  },
];

const CATEGORY_META = {
  threat: { label: "Threat", icon: ShieldAlert, className: "bg-rose-50 text-rose-600 border-rose-200" },
  fault: { label: "Device Fault", icon: Wrench, className: "bg-amber-50 text-amber-600 border-amber-200" },
  normal: { label: "Normal", icon: ShieldCheck, className: "bg-emerald-50 text-emerald-600 border-emerald-200" },
};

const FILTERS = [
  { id: "all", label: "All" },
  { id: "threat", label: "Threats" },
  { id: "fault", label: "Device Faults" },
  { id: "normal", label: "Normal" },
];

/* ------------------------------------------------------------------ */
/*  Page                                                               */
/* ------------------------------------------------------------------ */

export default function FaultLibrary() {
  const [selectedId, setSelectedId] = useState(FAULTS[1].id); // default to gamma
  const [filter, setFilter] = useState("all");

  const visible = filter === "all" ? FAULTS : FAULTS.filter((f) => f.category === filter);
  const selected = FAULTS.find((f) => f.id === selectedId) ?? visible[0];
  const meta = CATEGORY_META[selected.category];
  const Diagram = selected.Diagram;

  return (
    <div className="min-h-screen bg-slate-50">
      <div className="max-w-6xl mx-auto px-6 py-10">
        <div className="mb-8">
          <p className="text-xs font-semibold tracking-wider text-indigo-600 uppercase mb-2">Fault Library</p>
          <h1 className="text-4xl font-bold text-slate-900 mb-2">How each class occurs</h1>
          <p className="text-slate-500 max-w-2xl">
            A plain-language, visual guide to what's physically happening behind each classification —
            no quantum optics background required.
          </p>
        </div>

        <div className="flex gap-2 mb-6">
          {FILTERS.map((f) => (
            <button
              key={f.id}
              onClick={() => setFilter(f.id)}
              className={`px-4 py-2 rounded-lg text-sm font-medium border transition-colors ${
                filter === f.id
                  ? "bg-indigo-600 text-white border-indigo-600"
                  : "bg-white text-slate-600 border-slate-200 hover:border-slate-300"
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-[280px_1fr] gap-6">
          {/* Class list */}
          <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden h-fit">
            {visible.map((f) => {
              const m = CATEGORY_META[f.category];
              const Icon = m.icon;
              const active = f.id === selected.id;
              return (
                <button
                  key={f.id}
                  onClick={() => setSelectedId(f.id)}
                  className={`w-full flex items-center gap-3 px-4 py-3 text-left border-b border-slate-100 last:border-b-0 transition-colors ${
                    active ? "bg-indigo-50" : "hover:bg-slate-50"
                  }`}
                >
                  <Icon className={`w-4 h-4 flex-shrink-0 ${active ? "text-indigo-600" : "text-slate-400"}`} />
                  <div className="min-w-0">
                    <p className={`text-sm font-semibold truncate ${active ? "text-indigo-700" : "text-slate-800"}`}>
                      {f.label}
                    </p>
                    <p className="text-xs text-slate-400 truncate">{f.oneLiner}</p>
                  </div>
                  <ChevronRight className={`w-4 h-4 ml-auto flex-shrink-0 ${active ? "text-indigo-400" : "text-slate-300"}`} />
                </button>
              );
            })}
          </div>

          {/* Detail panel */}
          <div className="bg-white rounded-2xl border border-slate-200 p-8">
            <div className="flex items-start justify-between mb-1">
              <div>
                <span
                  className={`inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-full border ${meta.className}`}
                >
                  <meta.icon className="w-3 h-3" />
                  {meta.label}
                </span>
                <h2 className="text-2xl font-bold text-slate-900 mt-3">{selected.title}</h2>
                <p className="text-sm text-slate-400 mt-1">
                  predicted_class = <code className="bg-slate-100 px-1.5 py-0.5 rounded">{selected.label}</code>
                </p>
              </div>
            </div>

            <div className="bg-slate-50 rounded-xl border border-slate-200 my-6 flex items-center justify-center py-4">
              <Diagram />
            </div>

            <p className="text-slate-600 leading-relaxed mb-6">{selected.explanation}</p>

            <div className="border-t border-slate-100 pt-5">
              <p className="text-xs font-semibold tracking-wide text-slate-400 uppercase mb-3">
                How it shows up in the data
              </p>
              <ul className="space-y-2">
                {selected.signature.map((s, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-slate-600">
                    <ArrowRight className="w-3.5 h-3.5 mt-0.5 text-indigo-400 flex-shrink-0" />
                    <span>{s}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
