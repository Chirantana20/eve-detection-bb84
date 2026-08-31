# QKD Monitor — BB84 Fault Classification

Machine-learning-based fault attribution for decoy-state BB84 quantum key
distribution links: instead of only flagging *that* a session's error rate
is too high, this project classifies *why* — distinguishing a genuine
eavesdropping attack from specific, fixable device imperfections.

## Motivation

Most QKD monitoring reduces every session to one question: is the quantum
bit error rate (QBER) low enough to trust the key? If it crosses a
threshold, the session is aborted — but that single number can't say why
it crossed. An eavesdropper intercepting and resending photons and a laser
drifting out of calibration can produce a similar-looking rise in QBER,
yet they call for entirely different responses: one is a security
incident, the other is a maintenance ticket.

This project treats that distinction as the problem worth solving. The
classifier is trained to separate **ten** distinct root causes from the
raw click statistics of a session, rather than a binary threat/no-threat
verdict:

| Class | Meaning |
|---|---|
| `normal` | Clean channel, all devices nominal |
| `gamma` | Intercept-resend attack (Eve) — the actual security threat |
| `delta1` | State-preparation error in the Z basis |
| `delta3` | State-preparation error in the X basis |
| `theta1` | Phase drift on the φ0X state |
| `theta2` | Phase drift on the φ1X state |
| `lambda_` | Source intensity fluctuation |
| `Pap` | Detector after-pulsing |
| `tau_dt` | Detector dead-time loss |
| `Delta_eta` | Detector efficiency mismatch between Det0 and Det1 |

As QKD moves from lab demonstrations into real infrastructure — metro
fiber links, national quantum-secure networks, satellite-to-ground
channels — this kind of interpretable, cause-aware monitoring is what
makes a link *maintainable*, not just secure in principle:

- **Faster recovery** — pointing at "detector efficiency mismatch" lets an
  operator recalibrate or swap the right component, instead of working
  through a checklist of possible causes.
- **Fewer false security responses** — treating every anomaly as a
  possible attacker means every device hiccup triggers a security-grade
  response (re-keying, session teardown, incident review). Separating
  benign drift from real eavesdropping keeps that response proportionate.
- **Continuous health monitoring** — scoring every session in real time
  turns QBER from a single gatekeeping number into an ongoing signal
  about hardware health, catching gradual drift before it fails outright.
- **A path toward self-calibrating links** — reliable fault attribution is
  the prerequisite for automated correction: identifying "intensity
  fluctuation" and adjusting the source without manual intervention.

## How it works

```
generate_data.py              analytical BB84 session generator
      │                       (closed-form detection-probability equations,
      │                        Xu et al., Sci. China Inf. Sci., 2024 —
      │                        NOT a circuit-level quantum simulation)
      ▼
decoy_bb84_dataset*.csv        83 physics-derived features per session
      │                        (32 raw click counts + 51 derived features:
      │                         QBER splits, decoy-state yield bounds,
      │                         detector asymmetry, cross-basis leakage...)
      ▼
logistic_regression.py         trains + evaluates the classifier
      │                        (~82% accuracy, strong recall on `gamma`)
      ▼
models/logistic_regression_model.joblib
      │
      ▼
backend/app (FastAPI)          simulate_stream.py replays held-out
      │                        sessions on a timer, scores them, and
      │                        writes results to SQLite; the API is a
      │                        read-only layer over that DB
      ▼
frontend (React + Vite)        dashboard, session history, and a
                                per-fault-class "fault library"
```

### Live BB84 demo (`/demo`)

A separate, qualitative module: a real per-qubit **Qiskit** circuit
simulation of a single BB84 exchange (Alice prepares → optional Eve
intercept-resends → Bob measures → sifting), with a step-by-step
visualization of QBER emerging from measurement collapse. This is
intentionally distinct from `generate_data.py` — it doesn't feed the
training pipeline — and exists to make the physics behind the ML
features concrete: run it with Eve off and QBER sits at 0%; turn Eve on
and it jumps to ~25%, well past the ~11% Shor-Preskill security bound at
which no secure key can be distilled from the sifted string.

## Project structure

```
backend/
  generate_data.py           analytical dataset generator
  logistic_regression.py     model training
  simulate_stream.py         standalone live-session simulator (separate process)
  app/
    main.py                  FastAPI entry point
    api/                     sessions, stats, demo (BB84) routers
    ml/                      scorer + simulator used by simulate_stream.py
    quantum/                 Qiskit BB84 circuit simulator (demo only)
    db/                      SQLModel models + CRUD
    core/config.py           class names, thresholds, paths
frontend/
  src/
    pages/                   Dashboard, Sessions, SessionDetail, FaultLibrary, BB84Demo, About
    components/               shared UI (charts, tables, error/loading states)
    api/api.js                backend client
```

## Setup

### Backend

```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# one-time: generate a dataset and train the model (or use the ones committed)
python generate_data.py --n_samples 500
python train_logistic_regression.py

# run the API (serves the dashboard/session data)
uvicorn app.main:app --reload --port 8000

# in a second terminal: feed it live scored sessions
python simulate_stream.py
```

The API and the simulator are deliberately separate processes — the API
only ever reads from the SQLite DB; `simulate_stream.py` is the only
thing that writes to it.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Expects the backend at `http://127.0.0.1:8000`.

## Team

Developed at BIT Bengaluru (VTU).

## References

Xu, F. et al. "Automatically identifying imperfections and attacks in
practical quantum key distribution systems via machine learning."
*Science China Information Sciences*, Vol. 67, Oct 2024.
