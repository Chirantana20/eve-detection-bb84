"""
Standalone session simulator.

Runs as its own process (separate from the FastAPI server), replaying
sessions from the held-out dataset on a timer and writing scored
results into the shared SQLite DB. The API server just reads from
that DB — it has no idea this script exists, which is the point of
keeping simulation and serving decoupled.

Usage:
    python simulate_stream.py
    python simulate_stream.py --interval 2 --model logistic_regression
    python simulate_stream.py --count 50          # stop after 50 sessions
    python simulate_stream.py --seed 7             # reproducible run

Stop with Ctrl+C — it shuts down cleanly and prints a run summary.
"""
import argparse
import signal
import sys
import time
import warnings
from datetime import datetime

warnings.filterwarnings("ignore")

from app.core.config import DEFAULT_MODEL_NAME, SIMULATION_INTERVAL_SECONDS
from app.db.crud import create_session
from app.db.session import create_db_and_tables, session_scope
from app.ml.scorer import SessionScorer
from app.ml.simulator import SessionSimulator

# ANSI colors, no extra dependency needed for a console demo.
RED = "\033[91m"
YELLOW = "\033[93m"
GREEN = "\033[92m"
DIM = "\033[2m"
RESET = "\033[0m"

_running = True


def _handle_shutdown(signum, frame):
    global _running
    _running = False


def _color_for(result: dict) -> str:
    if result["is_threat"]:
        return RED
    if result["is_anomalous"]:
        return YELLOW
    return GREEN


def _log_line(i: int, true_label: str, result: dict) -> None:
    color = _color_for(result)
    ts = datetime.now().strftime("%H:%M:%S")
    match = "✓" if result["predicted_class"] == true_label else "✗"
    print(
        f"{DIM}[{ts}]{RESET} #{i:04d} "
        f"{DIM}true={true_label:10s}{RESET} "
        f"{color}pred={result['predicted_class']:10s}{RESET} "
        f"conf={result['confidence']:.2f} "
        f"gamma_p={result['gamma_probability']:.2f} "
        f"{DIM}match={match}{RESET}  "
        f"{color}{result['recommendation']}{RESET}"
    )


def run(model_name: str, interval: float, count: int | None, seed: int | None) -> None:
    create_db_and_tables()
    scorer = SessionScorer(model_name=model_name)
    sim = SessionSimulator(seed=seed)

    print(f"Simulating BB84 sessions with model='{model_name}', every {interval}s.")
    print("Press Ctrl+C to stop.\n")

    signal.signal(signal.SIGINT, _handle_shutdown)
    signal.signal(signal.SIGTERM, _handle_shutdown)

    counts = {"total": 0, "threats": 0, "anomalies": 0, "normal": 0}
    i = 0
    try:
        while _running and (count is None or i < count):
            i += 1
            features, true_label = sim.generate_session()
            result = scorer.score_row(features)

            with session_scope() as db:
                create_session(
                    db,
                    model_used=result["model_used"],
                    predicted_class=result["predicted_class"],
                    confidence=result["confidence"],
                    gamma_probability=result["gamma_probability"],
                    is_threat=result["is_threat"],
                    is_anomalous=result["is_anomalous"],
                    features=result["features"],
                    source="simulated",
                    true_label=true_label,
                )

            _log_line(i, true_label, result)

            counts["total"] += 1
            if result["is_threat"]:
                counts["threats"] += 1
            elif result["is_anomalous"]:
                counts["anomalies"] += 1
            else:
                counts["normal"] += 1

            if _running and (count is None or i < count):
                time.sleep(interval)
    finally:
        print("\n--- Run summary ---")
        print(f"Total sessions:   {counts['total']}")
        print(f"{GREEN}Normal:           {counts['normal']}{RESET}")
        print(f"{YELLOW}Faults/anomalies: {counts['anomalies']}{RESET}")
        print(f"{RED}Threats (gamma):  {counts['threats']}{RESET}")
        print("Stopped.")


def main():
    parser = argparse.ArgumentParser(description="Simulate a live stream of BB84 QKD sessions.")
    parser.add_argument("--model", default=DEFAULT_MODEL_NAME, help="Registered model name to score with.")
    parser.add_argument("--interval", type=float, default=SIMULATION_INTERVAL_SECONDS, help="Seconds between sessions.")
    parser.add_argument("--count", type=int, default=None, help="Stop after this many sessions (default: run forever).")
    parser.add_argument("--seed", type=int, default=None, help="Random seed, for a reproducible demo run.")
    args = parser.parse_args()

    run(model_name=args.model, interval=args.interval, count=args.count, seed=args.seed)


if __name__ == "__main__":
    main()