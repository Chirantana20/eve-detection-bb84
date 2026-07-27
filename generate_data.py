"""
Decoy-State BB84 Quantum Key Distribution — Dataset Generator
==============================================================
Analytical simulation based on:
  Xu et al., "Automatically identifying imperfections and attacks in
  practical quantum key distribution systems via machine learning"
  Science China Information Sciences, Vol. 67, Oct 2024.

What this script does
---------------------
Simulates thousands of BB84 QKD sessions. Each session uses a
Weak Coherent Source (WCS) at two laser intensities (signal mu1 and
decoy mu2) and records all 32 possible Alice-state -> Bob-detector
count combinations. From those 32 raw counts it derives 51 additional
physics-motivated features that each target a specific fault type.

The result is a CSV with 83 labelled features per session that a
machine learning model can use to classify what went wrong (or whether
an eavesdropper is present) in a QKD link.

Labels (10 classes)
-------------------
  normal     -- clean channel, all devices nominal
  delta1     -- state preparation error in Z basis (IM extinction ratio)
  delta3     -- state preparation error in X basis (IM extinction ratio)
  theta1     -- phase error on phi0X state (PM voltage deviation)
  theta2     -- phase error on phi1X state (PM voltage deviation)
  lambda_    -- intensity fluctuation (laser power instability)
  Pap        -- after-pulse noise from single-photon detectors
  tau_dt     -- detector dead-time loss at high pulse rates
  Delta_eta  -- detector efficiency mismatch between Det0 and Det1
  gamma      -- partial intercept-resend attack (Eve)

Feature groups
--------------
  A (8)  : QBER split by basis (Z/X) and intensity (signal/decoy)
  B (6)  : Per-state error rates and asymmetry between states
  C (6)  : Decoy-state yield bounds -- Y1, e1, gain analysis
  D (4)  : Detector click asymmetry (Det0 vs Det1)
  E (19) : Signal/decoy count ratios per state pair + statistics
  F (4)  : Cross-basis leakage fractions (should be 0.5 ideally)
  G (4)  : Total click counts and compression factor
  Raw(32): All M^mu_ab counts, log-scaled as log(1 + count)

Usage
-----
  # Default: 500 samples per class -> 5000 rows total
  python decoy_bb84_dataset.py

  # Larger dataset
  python decoy_bb84_dataset.py --n_samples 1000

  # Custom output path
  python decoy_bb84_dataset.py --n_samples 500 --out my_dataset.csv

Dependencies
------------
  pip install numpy pandas tqdm
"""

import numpy as np
import pandas as pd
from tqdm import tqdm
import argparse
import os
import time

# ── Imperfection parameter ranges (Xu et al. Table 2) ───────────────────────

IMPERFECTION_RANGES = {
    'delta1':    (0.0,    0.15),
    'delta3':    (0.0,    0.15),
    'theta1':    (0.0,    np.pi / 20),
    'theta2':    (0.0,    np.pi / 20),
    'lambda_':   (-0.15,  0.15),
    'Pap':       (0.0,    0.10),
    'tau_dt':    (1e-8,   1e-6),
    'Delta_eta': (0.1,    0.8),
    'gamma':     (0.0,    0.10),
}

LABEL_MAP = {
    0: 'normal',
    1: 'delta1',
    2: 'delta3',
    3: 'theta1',
    4: 'theta2',
    5: 'lambda_',
    6: 'Pap',
    7: 'tau_dt',
    8: 'Delta_eta',
    9: 'gamma',
}

_STATE = {0: 'phi0Z', 1: 'phi1Z', 2: 'phi0X', 3: 'phi1X'}


# ── Column name definitions ──────────────────────────────────────────────────

def _build_column_names():
    raw_cols = []
    for intensity_label in ('signal', 'decoy'):
        for a in range(4):
            for b in range(4):
                raw_cols.append(
                    f'log_count_{intensity_label}'
                    f'_{_STATE[a]}_sent'
                    f'_{_STATE[b]}_detected')

    grp_a = [
        'qber_zbasis_signal_intensity',
        'qber_zbasis_decoy_intensity',
        'qber_xbasis_signal_intensity',
        'qber_xbasis_decoy_intensity',
        'qber_zbasis_combined',
        'qber_xbasis_combined',
        'qber_zbasis_minus_xbasis',
        'qber_signal_minus_decoy_intensity',
    ]

    grp_b = [
        'error_rate_phi0Z_alice',
        'error_rate_phi1Z_alice',
        'error_rate_phi0X_alice',
        'error_rate_phi1X_alice',
        'error_asymmetry_zbasis_phi0Z_minus_phi1Z',
        'error_asymmetry_xbasis_phi0X_minus_phi1X',
    ]

    grp_c = [
        'gain_signal_intensity',
        'gain_decoy_intensity',
        'vacuum_yield_dark_count_estimate',
        'singlephoton_yield_lomachen_bound',
        'singlephoton_qber_upper_bound',
        'gain_ratio_deviation_from_poisson',
    ]

    grp_d = [
        'detector0_detector1_ratio_signal',
        'detector0_detector1_ratio_decoy',
        'detector0_detector1_ratio_zbasis',
        'detector0_detector1_ratio_xbasis',
    ]

    grp_e = []
    for a in range(4):
        for b in range(4):
            grp_e.append(
                f'signal_decoy_ratio_{_STATE[a]}_sent_{_STATE[b]}_detected')
    grp_e += [
        'intensity_ratio_mean_all_state_pairs',
        'intensity_ratio_std_all_state_pairs',
        'intensity_ratio_compression_factor',
    ]

    grp_f = [
        'crossbasis_leak_Zsent_Xmeas_det0_fraction',
        'crossbasis_leak_Zsent_Xmeas_det1_fraction',
        'crossbasis_leak_Xsent_Zmeas_det0_fraction',
        'crossbasis_leak_Xsent_Zmeas_det1_fraction',
    ]

    grp_g = [
        'total_clicks_signal_intensity',
        'total_clicks_decoy_intensity',
        'total_click_deviation_from_expected',
        'signal_to_decoy_count_compression',
    ]

    all_cols = raw_cols + grp_a + grp_b + grp_c + grp_d + grp_e + grp_f + grp_g
    assert len(all_cols) == len(set(all_cols)), "Duplicate column name!"
    return all_cols


ALL_FEATURE_COLS = _build_column_names()


# ── Quantum optics core ──────────────────────────────────────────────────────

def _state_overlap(a, b, delta1, delta3, theta1, theta2):
    d1 = d2 = delta1
    d3 = d4 = delta3
    states = [
        np.array([np.cos(d1/2), np.sin(d1/2)]),
        np.array([np.sin(d2/2), np.cos(d2/2)]),
        np.array([np.sin(np.pi/4+d3/2),
                  np.cos(np.pi/4+d3/2)*np.exp(1j*theta1)]),
        np.array([np.sin(np.pi/4+d4/2),
                  np.cos(np.pi/4+d4/2)*np.exp(1j*(np.pi+theta2))]),
    ]
    return float(abs(np.dot(states[a].conj(), states[b]))**2)


def _detection_prob(mu, a, b, eta0, eta1, d, Pap, delta1, delta3, theta1, theta2):
    eta = eta0 if b in (0, 2) else eta1
    ov  = _state_overlap(a, b, delta1, delta3, theta1, theta2)
    P = (np.exp(-mu*eta)*(1-d)*(np.exp(mu*eta*ov)-1+d)*(1+Pap)
         - Pap*d*(1-d)*np.exp(-mu*eta))
    return float(P)


def _detection_prob_with_eve(mu, a, b, gamma, eta0, eta1, d, Pap,
                              delta1, delta3, theta1, theta2):
    P_clean = _detection_prob(mu, a, b, eta0, eta1, d, Pap,
                              delta1, delta3, theta1, theta2)
    cross = {0:[2,3], 1:[2,3], 2:[0,1], 3:[0,1]}
    P_eve = (0.5*P_clean
             + 0.25*sum(_detection_prob(mu, c, b, eta0, eta1, d, Pap,
                                        delta1, delta3, theta1, theta2)
                        for c in cross[a]))
    return (1-gamma)*P_clean + gamma*P_eve


def _dead_time_correction(zeta, total_prob, tau_dt):
    return 1.0/(1.0+zeta*total_prob*tau_dt)


# ── 32-count raw vector ──────────────────────────────────────────────────────

def _compute_raw_counts(N, p, rng, sigma=5.3):
    mu1 = p['mu1']*(1+p['lambda_'])
    mu2 = p['mu2']*(1+p['lambda_'])
    counts = {}

    for mu_idx, mu, P_mu in [(1, mu1, p['P_mu1']), (2, mu2, p['P_mu2'])]:
        P_total = sum(
            0.25*_detection_prob_with_eve(mu, a, b, p['gamma'],
                 p['eta0'], p['eta1'], p['d'], p['Pap'],
                 p['delta1'], p['delta3'], p['theta1'], p['theta2'])
            for a in range(4) for b in range(4))
        cDT = _dead_time_correction(p['zeta'], P_total, p['tau_dt'])

        for a in range(4):
            for b in range(4):
                P = _detection_prob_with_eve(mu, a, b, p['gamma'],
                    p['eta0'], p['eta1'], p['d'], p['Pap'],
                    p['delta1'], p['delta3'], p['theta1'], p['theta2'])
                expected = 0.5*N*P_mu*0.25*cDT*P
                N_chi = N*P_mu
                if N_chi*P > 0:
                    beta = sigma/np.sqrt(N_chi*max(P, 1e-15))
                    std  = expected*beta
                    counts[(mu_idx,a,b)] = max(0.0, rng.normal(expected, std))
                else:
                    counts[(mu_idx,a,b)] = max(0.0, expected)
    return counts


# ── Derived feature engineering ──────────────────────────────────────────────

def _derive_features(counts, p, N):
    f = {}
    sdiv = lambda a, b: float(a/b) if b > 1.0 else 0.0

    mu1 = p['mu1']*(1+p['lambda_'])
    mu2 = p['mu2']*(1+p['lambda_'])

    # Group A: QBER by basis and intensity
    for mi in [1, 2]:
        corr_Z = counts[(mi,0,0)] + counts[(mi,1,1)]
        err_Z  = counts[(mi,0,1)] + counts[(mi,1,0)]
        corr_X = counts[(mi,2,2)] + counts[(mi,3,3)]
        err_X  = counts[(mi,2,3)] + counts[(mi,3,2)]
        lb = 'signal' if mi == 1 else 'decoy'
        f[f'qber_zbasis_{lb}_intensity'] = sdiv(err_Z, corr_Z+err_Z)
        f[f'qber_xbasis_{lb}_intensity'] = sdiv(err_X, corr_X+err_X)

    f['qber_zbasis_combined']     = 0.5*(f['qber_zbasis_signal_intensity']+
                                         f['qber_zbasis_decoy_intensity'])
    f['qber_xbasis_combined']     = 0.5*(f['qber_xbasis_signal_intensity']+
                                         f['qber_xbasis_decoy_intensity'])
    f['qber_zbasis_minus_xbasis'] = (f['qber_zbasis_combined']-
                                     f['qber_xbasis_combined'])
    f['qber_signal_minus_decoy_intensity'] = (f['qber_zbasis_signal_intensity']-
                                               f['qber_zbasis_decoy_intensity'])

    # Group B: Per-state error rates and asymmetry
    dZ0 = counts[(1,0,0)]+counts[(1,0,1)]
    dZ1 = counts[(1,1,0)]+counts[(1,1,1)]
    dX0 = counts[(1,2,2)]+counts[(1,2,3)]
    dX1 = counts[(1,3,2)]+counts[(1,3,3)]
    f['error_rate_phi0Z_alice'] = sdiv(counts[(1,0,1)], dZ0)
    f['error_rate_phi1Z_alice'] = sdiv(counts[(1,1,0)], dZ1)
    f['error_rate_phi0X_alice'] = sdiv(counts[(1,2,3)], dX0)
    f['error_rate_phi1X_alice'] = sdiv(counts[(1,3,2)], dX1)
    f['error_asymmetry_zbasis_phi0Z_minus_phi1Z'] = (f['error_rate_phi0Z_alice']-
                                                      f['error_rate_phi1Z_alice'])
    f['error_asymmetry_xbasis_phi0X_minus_phi1X'] = (f['error_rate_phi0X_alice']-
                                                      f['error_rate_phi1X_alice'])

    # Group C: Decoy-state yield analysis
    total_mu1 = sum(counts[(1,a,b)] for a in range(4) for b in range(4))
    total_mu2 = sum(counts[(2,a,b)] for a in range(4) for b in range(4))
    Q_mu1 = sdiv(total_mu1, 0.5*N*p['P_mu1'])
    Q_mu2 = sdiv(total_mu2, 0.5*N*p['P_mu2'])
    f['gain_signal_intensity'] = Q_mu1
    f['gain_decoy_intensity']  = Q_mu2

    Y0 = 2.0*p['d']
    f['vacuum_yield_dark_count_estimate'] = Y0

    denom_Y1 = mu1*mu2 - mu2**2
    if denom_Y1 > 1e-12:
        Y1 = ((mu1/denom_Y1)*
              (Q_mu2*np.exp(mu2)
               - Q_mu1*np.exp(mu1)*(mu2/mu1)**2
               - ((mu1**2-mu2**2)/mu1**2)*Y0))
    else:
        Y1 = 0.0
    f['singlephoton_yield_lomachen_bound'] = max(0.0, float(Y1))

    err_mu2 = (counts[(2,0,1)]+counts[(2,1,0)]+
               counts[(2,2,3)]+counts[(2,3,2)])
    e_mu2 = sdiv(err_mu2, total_mu2)
    e1_num = e_mu2*Q_mu2*np.exp(mu2) - Y0/2.0
    e1_den = f['singlephoton_yield_lomachen_bound']*mu2
    f['singlephoton_qber_upper_bound'] = min(0.5, max(0.0, sdiv(e1_num, e1_den)))

    poisson_expected = (mu1/mu2)*np.exp(mu2-mu1)
    f['gain_ratio_deviation_from_poisson'] = (sdiv(Q_mu1, Q_mu2*poisson_expected+1e-30)-1.0)

    # Group D: Detector asymmetry
    for mi, lb in [(1,'signal'),(2,'decoy')]:
        d0 = sum(counts[(mi,a,b)] for a in range(4) for b in [0,2])
        d1 = sum(counts[(mi,a,b)] for a in range(4) for b in [1,3])
        f[f'detector0_detector1_ratio_{lb}'] = sdiv(d0, d1+1.0)

    det0Z = sum(counts[(1,a,0)] for a in range(4))
    det1Z = sum(counts[(1,a,1)] for a in range(4))
    det0X = sum(counts[(1,a,2)] for a in range(4))
    det1X = sum(counts[(1,a,3)] for a in range(4))
    f['detector0_detector1_ratio_zbasis'] = sdiv(det0Z, det1Z+1.0)
    f['detector0_detector1_ratio_xbasis'] = sdiv(det0X, det1X+1.0)

    # Group E: Signal/decoy count ratios per state pair + statistics
    ratios = []
    for a in range(4):
        for b in range(4):
            key = f'signal_decoy_ratio_{_STATE[a]}_sent_{_STATE[b]}_detected'
            r   = sdiv(counts[(1,a,b)], counts[(2,a,b)]+1.0)
            f[key] = r
            ratios.append(r)
    f['intensity_ratio_mean_all_state_pairs'] = float(np.mean(ratios))
    f['intensity_ratio_std_all_state_pairs']  = float(np.std(ratios))
    diag_mean = np.mean([ratios[0], ratios[5], ratios[10], ratios[15]])
    f['intensity_ratio_compression_factor']   = (
        sdiv(f['intensity_ratio_mean_all_state_pairs'], diag_mean+1e-6)-1.0)

    # Group F: Cross-basis leakage fractions
    ZX = sum(counts[(1,a,b)] for a in [0,1] for b in [2,3])
    f['crossbasis_leak_Zsent_Xmeas_det0_fraction'] = sdiv(
        sum(counts[(1,a,2)] for a in [0,1]), ZX)
    f['crossbasis_leak_Zsent_Xmeas_det1_fraction'] = sdiv(
        sum(counts[(1,a,3)] for a in [0,1]), ZX)
    XZ = sum(counts[(1,a,b)] for a in [2,3] for b in [0,1])
    f['crossbasis_leak_Xsent_Zmeas_det0_fraction'] = sdiv(
        sum(counts[(1,a,0)] for a in [2,3]), XZ)
    f['crossbasis_leak_Xsent_Zmeas_det1_fraction'] = sdiv(
        sum(counts[(1,a,1)] for a in [2,3]), XZ)

    # Group G: Total count rate statistics
    f['total_clicks_signal_intensity'] = float(total_mu1)
    f['total_clicks_decoy_intensity']  = float(total_mu2)
    expected_signal = 0.5*N*p['P_mu1']*(1.0-np.exp(-mu1*p['eta0']))
    f['total_click_deviation_from_expected'] = sdiv(
        total_mu1-expected_signal, expected_signal+1.0)
    nominal_ratio = (mu1/mu2)*(p['P_mu1']/p['P_mu2'])
    f['signal_to_decoy_count_compression'] = (
        sdiv(total_mu1, total_mu2*nominal_ratio+1.0)-1.0)

    return f


# Build ordered derived column list by running once on dummy data
_DUMMY_P = dict(mu1=0.5, mu2=0.1, P_mu1=0.5, P_mu2=0.25, eta0=0.5, eta1=0.5,
                d=1e-6, Pap=0.0, delta1=0.0, delta3=0.0, theta1=0.0, theta2=0.0,
                lambda_=0.0, tau_dt=1e-8, zeta=1e8, gamma=0.0)
_DUMMY_RNG    = np.random.default_rng(0)
_DUMMY_COUNTS = _compute_raw_counts(int(1e8), _DUMMY_P, _DUMMY_RNG)
DERIVED_COLS  = list(_derive_features(_DUMMY_COUNTS, _DUMMY_P, int(1e8)).keys())
assert len(DERIVED_COLS) == 51, f"Expected 51 derived features, got {len(DERIVED_COLS)}"


# ── System parameter sampling ─────────────────────────────────────────────────

def _sample_system_params(rng):
    N          = 10**rng.uniform(8, 10)
    d          = 10**rng.uniform(-8, -6)
    eta        = rng.uniform(0.1, 0.9)
    L          = rng.uniform(0, 100)
    eta_ch     = 10**(-0.2*L/10)
    eta_eff    = eta*eta_ch
    return {'N':N, 'd':d, 'eta0':eta_eff, 'eta1':eta_eff,
            'mu1':0.5, 'mu2':0.1, 'P_mu1':0.5, 'P_mu2':0.25, 'zeta':1e8}


def _nominal_imperfections():
    return {'delta1':0.0, 'delta3':0.0, 'theta1':0.0, 'theta2':0.0,
            'lambda_':0.0, 'Pap':0.0, 'tau_dt':1e-8, 'gamma':0.0}


# ── Dataset generation ───────────────────────────────────────────────────────

def generate_dataset(n_samples_per_class=500, seed=42):
    """
    Generate the full labelled dataset with all 83 features.

    Parameters
    ----------
    n_samples_per_class : int
        Rows per fault class. Total rows = n_samples_per_class * 10.
        Default 500 -> 5000 total rows.

    Returns
    -------
    pd.DataFrame  shape (n_total, 85)
        83 feature columns + 'label' (int) + 'label_name' (str)
    """
    rng  = np.random.default_rng(seed)
    rows, labels, label_names = [], [], []

    for label_id, fault_name in tqdm(list(LABEL_MAP.items()),
                                     desc='Generating classes'):
        for _ in range(n_samples_per_class):
            sys_p = _sample_system_params(rng)
            imp_p = _nominal_imperfections()
            p     = {**sys_p, **imp_p}

            if fault_name == 'normal':
                # Tiny realistic residual imperfections
                p['delta1']  = rng.uniform(0.0,    0.005)
                p['delta3']  = rng.uniform(0.0,    0.005)
                p['theta1']  = rng.uniform(0.0,    np.pi/200)
                p['theta2']  = rng.uniform(0.0,    np.pi/200)
                p['lambda_'] = rng.uniform(-0.02,   0.02)
                p['Pap']     = rng.uniform(0.0,    0.005)
                p['tau_dt']  = rng.uniform(1e-8,   5e-8)
            else:
                lo, hi = IMPERFECTION_RANGES[fault_name]
                value  = rng.uniform(lo, hi)
                if fault_name == 'Delta_eta':
                    p['eta1'] = max(0.01, p['eta0']-value)
                else:
                    p[fault_name] = value

            N          = int(p['N'])
            raw_counts = _compute_raw_counts(N, p, rng)

            raw_vector = np.log1p([
                raw_counts[(mi, a, b)]
                for mi in [1, 2]
                for a  in range(4)
                for b  in range(4)])

            derived_dict   = _derive_features(raw_counts, p, N)
            derived_vector = np.array([derived_dict[c] for c in DERIVED_COLS])

            rows.append(np.concatenate([raw_vector, derived_vector]))
            labels.append(label_id)
            label_names.append(fault_name)

    df = pd.DataFrame(np.array(rows), columns=ALL_FEATURE_COLS)
    df['label']      = labels
    df['label_name'] = label_names
    return df


# ── CLI ──────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Decoy-State BB84 dataset generator — 83 physics features')
    parser.add_argument('--n_samples', type=int, default=500,
                        help='Samples per class (default 500 -> 5000 total)')
    parser.add_argument('--seed',      type=int, default=42)
    parser.add_argument('--out',       type=str, default='decoy_bb84_dataset.csv')
    args = parser.parse_args()

    n_total = args.n_samples * len(LABEL_MAP)
    print(f'\n{"="*60}')
    print(f'  Decoy-State BB84 Dataset Generator')
    print(f'{"="*60}')
    print(f'  Classes      : {len(LABEL_MAP)}  ({", ".join(LABEL_MAP.values())})')
    print(f'  Samples/class: {args.n_samples}')
    print(f'  Total rows   : {n_total}')
    print(f'  Features     : {len(ALL_FEATURE_COLS)}  (32 raw + 51 derived)')
    print(f'  Seed         : {args.seed}')
    print(f'  Output       : {args.out}')
    print(f'{"="*60}\n')

    t0 = time.time()
    df = generate_dataset(n_samples_per_class=args.n_samples, seed=args.seed)
    elapsed = time.time() - t0

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), args.out)
    df.to_csv(out_path, index=False)

    print(f'\n{"="*60}')
    print(f'  Done in {elapsed:.1f}s')
    print(f'  Saved  -> {out_path}')
    print(f'  Shape  : {df.shape[0]} rows x {df.shape[1]} columns')
    print(f'{"="*60}')

    print('\nClass distribution:')
    for cls, cnt in df['label_name'].value_counts().sort_index().items():
        print(f'  {cls:<12s}: {cnt} samples')

    print('\nKey feature means per class:')
    key = ['qber_zbasis_combined', 'qber_xbasis_combined',
           'qber_zbasis_minus_xbasis',
           'error_asymmetry_zbasis_phi0Z_minus_phi1Z',
           'error_asymmetry_xbasis_phi0X_minus_phi1X',
           'singlephoton_yield_lomachen_bound',
           'detector0_detector1_ratio_signal',
           'intensity_ratio_mean_all_state_pairs',
           'signal_to_decoy_count_compression',
           'crossbasis_leak_Zsent_Xmeas_det0_fraction']
    print(df.groupby('label_name')[key].mean().round(4).to_string())

    print('\nAll 83 feature columns:')
    for i, col in enumerate(ALL_FEATURE_COLS, 1):
        print(f'  {i:>3}. {col}')