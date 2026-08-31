"""
Circuit-level BB84 simulator — the qualitative companion to generate_data.py.

generate_data.py never touches a qubit: it derives click statistics
straight from the closed-form detection-probability equations in Xu et
al. (2024) and is what actually produces the training data. This module
is the opposite kind of thing on purpose. It builds and evolves a real
single-qubit Qiskit circuit per photon, so a state genuinely collapses
when Eve measures it. Useful for (a) sanity-checking that the physical
intuition behind the analytical model holds up qubit-by-qubit, and (b)
a "watch a single BB84 exchange happen" demo. It is not used anywhere
in the ML training/scoring pipeline and is not meant to scale past a
demo-sized number of qubits (a few dozen).

Protocol modeled per qubit
---------------------------
  1. Alice picks a random bit and a random basis (Z or X), and prepares
     a single qubit accordingly.
  2. If Eve is present: she measures in a random basis of her own
     (intercept), which collapses the qubit, then re-prepares a fresh
     qubit matching what she measured and sends that on (resend). This
     is the textbook intercept-resend attack.
  3. Bob picks a random basis and measures the qubit he receives.
  4. Sifting: Alice and Bob keep only the qubits where their bases
     happened to match, and discard the rest.

No shot-based Aer simulator is used or needed: each qubit's exact
measurement probabilities are computed from its statevector, and the
classical outcome is sampled from those probabilities directly. That
keeps this dependency-light (plain `qiskit`, no `qiskit-aer`) and fast
enough to run per-request in the API.
"""
from dataclasses import dataclass, asdict
from typing import Optional

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

# Textbook rule of thumb: intercept-resend on every qubit introduces
# ~25% QBER on the sifted key. Real deployments flag eavesdropping well
# below that (see Delta_eta / gamma handling in the ML pipeline itself)
# but for a *qualitative* demo we use a threshold roughly halfway
# between "normal channel noise" and "an attacker on every qubit" so a
# clean run and an Eve run land on opposite sides of it.
DETECTION_THRESHOLD = 0.11

MIN_BITS = 4
MAX_BITS = 48


@dataclass
class QubitTrace:
    index: int
    alice_bit: int
    alice_basis: str
    eve_basis: Optional[str]
    eve_bit: Optional[int]
    bob_basis: str
    bob_bit: int
    sifted: bool
    mismatch: Optional[bool]


def _prepare(bit: int, basis: str) -> QuantumCircuit:
    qc = QuantumCircuit(1)
    if bit == 1:
        qc.x(0)
    if basis == "X":
        qc.h(0)
    return qc


def _measure(qc: QuantumCircuit, basis: str, rng: np.random.Generator) -> int:
    """Rotate into the measurement basis, take exact probabilities from
    the statevector, and sample one classical outcome from them."""
    qc = qc.copy()
    if basis == "X":
        qc.h(0)
    probs = Statevector.from_instruction(qc).probabilities()
    return int(rng.choice([0, 1], p=probs))


def run_bb84(n_bits: int, eve_present: bool, seed: Optional[int] = None) -> dict:
    if not (MIN_BITS <= n_bits <= MAX_BITS):
        raise ValueError(f"n_bits must be between {MIN_BITS} and {MAX_BITS}")

    rng = np.random.default_rng(seed)
    bases = ["Z", "X"]

    trace: list[QubitTrace] = []
    for i in range(n_bits):
        alice_bit = int(rng.integers(0, 2))
        alice_basis = bases[rng.integers(0, 2)]
        qc = _prepare(alice_bit, alice_basis)

        eve_basis = None
        eve_bit = None
        if eve_present:
            eve_basis = bases[rng.integers(0, 2)]
            eve_bit = _measure(qc, eve_basis, rng)
            # Eve's measurement collapsed the original qubit; she can
            # only forward what she reconstructs from her own outcome.
            qc = _prepare(eve_bit, eve_basis)

        bob_basis = bases[rng.integers(0, 2)]
        bob_bit = _measure(qc, bob_basis, rng)

        sifted = alice_basis == bob_basis
        mismatch = (alice_bit != bob_bit) if sifted else None

        trace.append(QubitTrace(
            index=i,
            alice_bit=alice_bit,
            alice_basis=alice_basis,
            eve_basis=eve_basis,
            eve_bit=eve_bit,
            bob_basis=bob_basis,
            bob_bit=bob_bit,
            sifted=sifted,
            mismatch=mismatch,
        ))

    sifted_qubits = [q for q in trace if q.sifted]
    alice_key = "".join(str(q.alice_bit) for q in sifted_qubits)
    bob_key = "".join(str(q.bob_bit) for q in sifted_qubits)
    mismatches = sum(1 for q in sifted_qubits if q.mismatch)
    qber = (mismatches / len(sifted_qubits)) if sifted_qubits else 0.0

    return {
        "n_bits": n_bits,
        "eve_present": eve_present,
        "qubits": [asdict(q) for q in trace],
        "alice_key": alice_key,
        "bob_key": bob_key,
        "sifted_length": len(sifted_qubits),
        "qber": qber,
        "eve_detected": qber > DETECTION_THRESHOLD,
        "detection_threshold": DETECTION_THRESHOLD,
    }
