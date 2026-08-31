"""
Qualitative BB84 demo endpoint.

Unlike sessions.py / stats.py, this router is NOT read-only over the
DB — it runs a live Qiskit circuit simulation per request and returns
the result directly. Nothing here is persisted, and it has no bearing
on the ML classifier or the scored-session dataset; it exists purely
to visualize a single BB84 exchange, with or without Eve, at the qubit
level.
"""
from fastapi import APIRouter, HTTPException

from app.quantum.bb84_circuit import MAX_BITS, MIN_BITS, run_bb84
from app.schemas import BB84DemoRequest, BB84DemoResponse

router = APIRouter(prefix="/demo", tags=["demo"])


@router.post("/bb84", response_model=BB84DemoResponse)
def simulate_bb84(request: BB84DemoRequest) -> BB84DemoResponse:
    """Run one BB84 exchange over `n_bits` qubits and return the full
    per-qubit trace plus the sifted-key/QBER summary."""
    if not (MIN_BITS <= request.n_bits <= MAX_BITS):
        raise HTTPException(
            status_code=422,
            detail=f"n_bits must be between {MIN_BITS} and {MAX_BITS}",
        )
    result = run_bb84(
        n_bits=request.n_bits,
        eve_present=request.eve_present,
        seed=request.seed,
    )
    return BB84DemoResponse(**result)
