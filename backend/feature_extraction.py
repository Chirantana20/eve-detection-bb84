"""
Raw pulse -> 83-feature extraction for BB84 decoy-state sessions.

Ported directly from the real dataset generator (`decoy_bb84_dataset.py`,
based on Xu et al., Sci. China Inf. Sci. 2024) — every formula below is
copied from that script's `_derive_features()`, not reconstructed from
the docx's plain-English description. This replaces an earlier version
of this file written before the generator source was available; see
`KNOWN_LIMITATIONS` at the bottom for the one real gap that's left.

--------------------------------------------------------------------
STAGE 1 — raw pulses to 32 counts (unchanged from before)
--------------------------------------------------------------------
Input: one row per pulse Alice sent, with columns:
    intensity        : 'signal' or 'decoy'
    sent_state       : 'phi0Z' | 'phi1Z' | 'phi0X' | 'phi1X'
    detected_state   : 'phi0Z' | 'phi1Z' | 'phi0X' | 'phi1X' | None (no click)

--------------------------------------------------------------------
STAGE 2 — 32 counts to the other 51 features
--------------------------------------------------------------------
Pure arithmetic on the 32 counts, using two protocol constants that are
fixed by the generator (P_mu1=0.5, P_mu2=0.25 — the probabilities Alice's
intensity modulator picks signal/decoy; the leftover 0.25 is an unused
vacuum-state slot) and two genuine external calibration inputs:
dark_count_rate and expected_transmittance. See CalibrationParams and
KNOWN_LIMITATIONS below for exactly where each is used and why.
"""
import math
from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd

SENT_STATES = ["phi0Z", "phi1Z", "phi0X", "phi1X"]
DETECTED_STATES = ["phi0Z", "phi1Z", "phi0X", "phi1X"]
INTENSITIES = ["signal", "decoy"]

_EPS = 1e-30


@dataclass
class CalibrationParams:
    # Protocol constants — fixed by the generator/paper design, not
    # per-session unknowns. Only change these if your actual system
    # uses a different intensity modulator configuration.
    mu_signal: float = 0.5    # nominal signal intensity (mu1)
    mu_decoy: float = 0.1     # nominal decoy intensity (mu2)
    p_mu_signal: float = 0.5  # probability Alice's IM picks signal intensity
    p_mu_decoy: float = 0.25  # probability Alice's IM picks decoy intensity

    # Genuine external calibration — cannot be derived from a single
    # session's own data (see KNOWN_LIMITATIONS).
    dark_count_rate: float = 1e-6          # 'd' in the generator; CALIBRATE per detector
    expected_transmittance: float = 0.3    # 'eta0'; CALIBRATE from a known-clean baseline

    # OPTIONAL: if you have an independent, real-time measurement of the
    # actual laser intensity (e.g. a power-meter tap), supply it here.
    # Providing these closes the lambda_ train/serve gap described in
    # KNOWN_LIMITATIONS — without them, mu_signal/mu_decoy (nominal) are
    # used, which is what the generator's own "expected" formulas do NOT
    # do internally (it uses the true, possibly-fluctuated intensity).
    measured_mu_signal: Optional[float] = None
    measured_mu_decoy: Optional[float] = None

    def effective_mu(self) -> tuple[float, float]:
        mu1 = self.measured_mu_signal if self.measured_mu_signal is not None else self.mu_signal
        mu2 = self.measured_mu_decoy if self.measured_mu_decoy is not None else self.mu_decoy
        return mu1, mu2


@dataclass
class RawCounts:
    counts: dict  # counts[intensity][sent_state][detected_state] -> float/int
    n_sent: dict  # n_sent[intensity] -> total pulses sent (clicks + losses)

    def get(self, intensity: str, sent: str, detected: str) -> float:
        return self.counts[intensity][sent][detected]

    def total_clicks(self, intensity: str) -> float:
        return sum(self.counts[intensity][s][d] for s in SENT_STATES for d in DETECTED_STATES)


def _sdiv(a: float, b: float) -> float:
    """Matches the generator's own `sdiv`: return 0 rather than a
    division result when the denominator is too small a raw count to
    trust (<=1 click) — not a generic epsilon guard."""
    return float(a / b) if b > 1.0 else 0.0


# ---------------------------------------------------------------------
# STAGE 1 (unchanged)
# ---------------------------------------------------------------------
def aggregate_pulse_events(events: pd.DataFrame) -> RawCounts:
    """Turn a raw per-pulse event log into the 32 raw counts + pulse totals."""
    required = {"intensity", "sent_state", "detected_state"}
    missing = required - set(events.columns)
    if missing:
        raise ValueError(f"events is missing required columns: {missing}")

    bad_intensity = set(events["intensity"].unique()) - set(INTENSITIES)
    if bad_intensity:
        raise ValueError(f"Unexpected intensity values: {bad_intensity}")
    bad_sent = set(events["sent_state"].unique()) - set(SENT_STATES)
    if bad_sent:
        raise ValueError(f"Unexpected sent_state values: {bad_sent}")

    n_sent = {i: int((events["intensity"] == i).sum()) for i in INTENSITIES}

    clicks = events.dropna(subset=["detected_state"])
    bad_detected = set(clicks["detected_state"].unique()) - set(DETECTED_STATES)
    if bad_detected:
        raise ValueError(f"Unexpected detected_state values: {bad_detected}")

    counts = {i: {s: {d: 0 for d in DETECTED_STATES} for s in SENT_STATES} for i in INTENSITIES}
    grouped = clicks.groupby(["intensity", "sent_state", "detected_state"]).size()
    for (intensity, sent, detected), n in grouped.items():
        counts[intensity][sent][detected] = int(n)

    return RawCounts(counts=counts, n_sent=n_sent)


# ---------------------------------------------------------------------
# STAGE 2 — ported line-for-line from the generator's _derive_features
# ---------------------------------------------------------------------
def compute_derived_features(rc: RawCounts, calib: CalibrationParams) -> dict:
    feats: dict[str, float] = {}
    c = rc.counts  # shorthand: c[intensity][sent][detected]
    S = SENT_STATES  # phi0Z, phi1Z, phi0X, phi1X == indices 0,1,2,3 in the generator

    mu1_true, mu2_true = calib.effective_mu()  # 'true' if measured_mu_* supplied, else nominal
    mu1_nom, mu2_nom = calib.mu_signal, calib.mu_decoy

    # --- Features 1-32: raw log-counts -----------------------------
    for intensity in INTENSITIES:
        for sent in SENT_STATES:
            for detected in DETECTED_STATES:
                feats[f"log_count_{intensity}_{sent}_sent_{detected}_detected"] = math.log1p(
                    c[intensity][sent][detected]
                )

    # --- Group A (33-40): QBER by basis and intensity ---------------
    # Computed in canonical column order (z_signal, z_decoy, x_signal,
    # x_decoy) so the dict's key order matches feature_columns.json —
    # required because of the swap bug noted below.
    def _qber(intensity, basis):
        if basis == "Z":
            corr = c[intensity][S[0]][S[0]] + c[intensity][S[1]][S[1]]
            err = c[intensity][S[0]][S[1]] + c[intensity][S[1]][S[0]]
        else:
            corr = c[intensity][S[2]][S[2]] + c[intensity][S[3]][S[3]]
            err = c[intensity][S[2]][S[3]] + c[intensity][S[3]][S[2]]
        return _sdiv(err, corr + err)

    qber_z_sig = _qber("signal", "Z")
    qber_z_dec_true = _qber("decoy", "Z")
    qber_x_sig_true = _qber("signal", "X")
    qber_x_dec = _qber("decoy", "X")

    feats["qber_zbasis_signal_intensity"] = qber_z_sig
    # KNOWN GENERATOR BUG, replicated deliberately for model compatibility:
    # the real dataset generator computes these two values correctly
    # internally, but writes them to the CSV under SWAPPED column names
    # (verified directly against decoy_bb84_dataset.csv: the
    # 'qber_zbasis_decoy_intensity' column correlates at r=0.9999997
    # with the true qber_xbasis_signal_intensity value, and vice versa).
    # Since the shipped model was trained on the mislabeled CSV, this
    # swap must be replicated here or the model receives features in a
    # mapping it never saw. qber_zbasis_combined etc. below still use
    # the CORRECT (unswapped) values, matching the generator's own
    # internal order of operations.
    feats["qber_zbasis_decoy_intensity"] = qber_x_sig_true
    feats["qber_xbasis_signal_intensity"] = qber_z_dec_true
    feats["qber_xbasis_decoy_intensity"] = qber_x_dec

    feats["qber_zbasis_combined"] = 0.5 * (qber_z_sig + qber_z_dec_true)
    feats["qber_xbasis_combined"] = 0.5 * (qber_x_sig_true + qber_x_dec)
    feats["qber_zbasis_minus_xbasis"] = feats["qber_zbasis_combined"] - feats["qber_xbasis_combined"]
    feats["qber_signal_minus_decoy_intensity"] = qber_z_sig - qber_z_dec_true

    # --- Group B (41-46): per-state error rates — SIGNAL INTENSITY ONLY,
    # not combined with decoy (this differs from an earlier draft of
    # this file, which incorrectly combined both intensities here).
    sig = c["signal"]
    dZ0 = sig[S[0]][S[0]] + sig[S[0]][S[1]]
    dZ1 = sig[S[1]][S[0]] + sig[S[1]][S[1]]
    dX0 = sig[S[2]][S[2]] + sig[S[2]][S[3]]
    dX1 = sig[S[3]][S[2]] + sig[S[3]][S[3]]

    feats["error_rate_phi0Z_alice"] = _sdiv(sig[S[0]][S[1]], dZ0)
    feats["error_rate_phi1Z_alice"] = _sdiv(sig[S[1]][S[0]], dZ1)
    feats["error_rate_phi0X_alice"] = _sdiv(sig[S[2]][S[3]], dX0)
    feats["error_rate_phi1X_alice"] = _sdiv(sig[S[3]][S[2]], dX1)
    feats["error_asymmetry_zbasis_phi0Z_minus_phi1Z"] = (
        feats["error_rate_phi0Z_alice"] - feats["error_rate_phi1Z_alice"]
    )
    feats["error_asymmetry_xbasis_phi0X_minus_phi1X"] = (
        feats["error_rate_phi0X_alice"] - feats["error_rate_phi1X_alice"]
    )

    # --- Group C (47-52): decoy-state yield analysis -----------------
    total_mu1 = rc.total_clicks("signal")
    total_mu2 = rc.total_clicks("decoy")
    n_sent_sig = rc.n_sent["signal"]
    n_sent_dec = rc.n_sent["decoy"]

    # NOTE the factor of 2: the generator normalizes gain by
    # 0.5 * N * P_mu, and N * P_mu is exactly the real observable
    # "pulses actually sent at this intensity" (n_sent). So matching
    # its convention means dividing by HALF of n_sent, i.e. gain here
    # is 2x a naive total_clicks/n_sent estimate.
    Q_mu1 = _sdiv(total_mu1, 0.5 * n_sent_sig)
    Q_mu2 = _sdiv(total_mu2, 0.5 * n_sent_dec)
    feats["gain_signal_intensity"] = Q_mu1
    feats["gain_decoy_intensity"] = Q_mu2

    Y0 = 2.0 * calib.dark_count_rate
    feats["vacuum_yield_dark_count_estimate"] = Y0

    # Y1 (Lo-Ma-Chen bound) — uses mu1_true/mu2_true (the generator uses
    # the ACTUAL, possibly lambda_-fluctuated intensity here; see
    # KNOWN_LIMITATIONS for what that means when it's unknown).
    denom_Y1 = mu1_true * mu2_true - mu2_true ** 2
    if denom_Y1 > 1e-12:
        Y1 = (mu1_true / denom_Y1) * (
            Q_mu2 * math.exp(mu2_true)
            - Q_mu1 * math.exp(mu1_true) * (mu2_true / mu1_true) ** 2
            - ((mu1_true ** 2 - mu2_true ** 2) / mu1_true ** 2) * Y0
        )
    else:
        Y1 = 0.0
    Y1 = max(0.0, Y1)
    feats["singlephoton_yield_lomachen_bound"] = Y1

    # e1 upper bound — error rate over ALL decoy-intensity clicks
    # (including cross-basis), not just basis-matched ones.
    err_mu2 = (
        c["decoy"][S[0]][S[1]] + c["decoy"][S[1]][S[0]]
        + c["decoy"][S[2]][S[3]] + c["decoy"][S[3]][S[2]]
    )
    e_mu2 = _sdiv(err_mu2, total_mu2)
    e1_num = e_mu2 * Q_mu2 * math.exp(mu2_true) - Y0 / 2.0
    e1_den = Y1 * mu2_true
    feats["singlephoton_qber_upper_bound"] = min(0.5, max(0.0, _sdiv(e1_num, e1_den) if e1_den else 0.0))

    poisson_expected = (mu1_true / mu2_true) * math.exp(mu2_true - mu1_true)
    feats["gain_ratio_deviation_from_poisson"] = _sdiv(Q_mu1, Q_mu2 * poisson_expected + _EPS) - 1.0

    # --- Group D (53-56): detector asymmetry -------------------------
    for intensity, lb in [("signal", "signal"), ("decoy", "decoy")]:
        d0 = sum(c[intensity][s]["phi0Z"] for s in S) + sum(c[intensity][s]["phi0X"] for s in S)
        d1 = sum(c[intensity][s]["phi1Z"] for s in S) + sum(c[intensity][s]["phi1X"] for s in S)
        feats[f"detector0_detector1_ratio_{lb}"] = _sdiv(d0, d1 + 1.0)

    # zbasis/xbasis detector ratios use SIGNAL INTENSITY ONLY (matches
    # the generator; an earlier draft of this file incorrectly combined
    # both intensities here).
    det0Z = sum(sig[s]["phi0Z"] for s in S)
    det1Z = sum(sig[s]["phi1Z"] for s in S)
    det0X = sum(sig[s]["phi0X"] for s in S)
    det1X = sum(sig[s]["phi1X"] for s in S)
    feats["detector0_detector1_ratio_zbasis"] = _sdiv(det0Z, det1Z + 1.0)
    feats["detector0_detector1_ratio_xbasis"] = _sdiv(det0X, det1X + 1.0)

    # --- Group E (57-75): signal/decoy ratios per state pair ---------
    ratios = {}
    for sent in SENT_STATES:
        for detected in DETECTED_STATES:
            r = _sdiv(c["signal"][sent][detected], c["decoy"][sent][detected] + 1.0)
            feats[f"signal_decoy_ratio_{sent}_sent_{detected}_detected"] = r
            ratios[(sent, detected)] = r

    all_ratios = np.array(list(ratios.values()))
    diagonal_ratios = np.array([ratios[(s, s)] for s in SENT_STATES])
    diag_mean = diagonal_ratios.mean()

    feats["intensity_ratio_mean_all_state_pairs"] = float(all_ratios.mean())
    feats["intensity_ratio_std_all_state_pairs"] = float(all_ratios.std())
    feats["intensity_ratio_compression_factor"] = float(
        _sdiv(feats["intensity_ratio_mean_all_state_pairs"], diag_mean + 1e-6) - 1.0
    )

    # --- Group F (76-79): cross-basis leakage — SIGNAL INTENSITY ONLY
    # (matches the generator; an earlier draft combined both intensities).
    ZX = sum(sig[s][d] for s in ("phi0Z", "phi1Z") for d in ("phi0X", "phi1X"))
    feats["crossbasis_leak_Zsent_Xmeas_det0_fraction"] = _sdiv(
        sum(sig[s]["phi0X"] for s in ("phi0Z", "phi1Z")), ZX
    )
    feats["crossbasis_leak_Zsent_Xmeas_det1_fraction"] = _sdiv(
        sum(sig[s]["phi1X"] for s in ("phi0Z", "phi1Z")), ZX
    )
    XZ = sum(sig[s][d] for s in ("phi0X", "phi1X") for d in ("phi0Z", "phi1Z"))
    feats["crossbasis_leak_Xsent_Zmeas_det0_fraction"] = _sdiv(
        sum(sig[s]["phi0Z"] for s in ("phi0X", "phi1X")), XZ
    )
    feats["crossbasis_leak_Xsent_Zmeas_det1_fraction"] = _sdiv(
        sum(sig[s]["phi1Z"] for s in ("phi0X", "phi1X")), XZ
    )

    # --- Group G (80-83): total count-rate statistics -----------------
    feats["total_clicks_signal_intensity"] = float(total_mu1)
    feats["total_clicks_decoy_intensity"] = float(total_mu2)

    # expected_signal uses eta0 (assumed/calibrated transmittance) and
    # the NOMINAL mu1 here — see KNOWN_LIMITATIONS: the generator itself
    # uses the true (possibly fluctuated) mu1, which a real detector
    # can't know unless measured_mu_signal is supplied.
    expected_signal = 0.5 * n_sent_sig * (1.0 - math.exp(-mu1_true * calib.expected_transmittance))
    feats["total_click_deviation_from_expected"] = _sdiv(
        total_mu1 - expected_signal, expected_signal + 1.0
    )

    nominal_ratio = (mu1_true / mu2_true) * (calib.p_mu_signal / calib.p_mu_decoy)
    feats["signal_to_decoy_count_compression"] = (
        _sdiv(total_mu1, total_mu2 * nominal_ratio + 1.0) - 1.0
    )

    return feats


def extract_features(events: pd.DataFrame, calib: Optional[CalibrationParams] = None) -> dict:
    """Top-level convenience: raw pulse events -> 83-feature dict,
    ready to hand to app.ml.scorer.SessionScorer.score_row()."""
    calib = calib or CalibrationParams()
    rc = aggregate_pulse_events(events)
    return compute_derived_features(rc, calib)


# ---------------------------------------------------------------------
# KNOWN LIMITATIONS (read before deploying this against real hardware)
# ---------------------------------------------------------------------
KNOWN_LIMITATIONS = """
1. Two calibration inputs are genuinely external and cannot be derived
   from a single session's own data:
     - dark_count_rate: measure per-detector, independent of any session.
     - expected_transmittance (eta0): must come from an independent
       baseline (e.g. a known-clean reference measurement, or physical
       link-loss characterization). Do NOT self-estimate it from the
       current session's own observed gain — that would make
       total_click_deviation_from_expected blind to exactly the faults
       (Pap, tau_dt) it's meant to catch, since the estimate would
       already be contaminated by the fault you're trying to detect.

2. THE LAMBDA_ TRAIN/SERVE GAP (the one real remaining issue):
   The generator computes Y1, e1, gain_ratio_deviation_from_poisson,
   total_click_deviation_from_expected, and signal_to_decoy_count_compression
   using the laser's TRUE intensity (mu * (1 + lambda_)), not the nominal
   configured value. That's fine inside a simulator that knows its own
   ground truth, but a real detector normally only knows the NOMINAL
   mu1=0.5/mu2=0.1 it configured the laser to — the whole point of the
   lambda_ fault is that the true intensity has silently drifted from
   that. Using nominal mu at serve time (this file's default) means
   these five features will behave differently under a real lambda_
   event than they did in training, where the formulas' own privileged
   knowledge of the true mu keeps them artificially stable.
   This is a property of the dataset's own generation process, not a
   bug in this extraction code — it cannot be fully fixed without
   retraining on features computed the same "honest" way.
   Mitigation if you have it: if the laser intensity can be
   independently monitored (e.g. a power-meter tap), pass it via
   CalibrationParams.measured_mu_signal / measured_mu_decoy — that
   exactly reproduces the generator's own formula behavior and closes
   the gap.
"""