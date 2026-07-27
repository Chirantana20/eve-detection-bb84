"""
Integration test: ties db + ml together the same way the standalone
simulator script will — generate a session, score it, write it to the
DB, then read it back through the API schemas. Not a formal pytest
suite, just a smoke test to run before building on top of these layers.
"""
import sys
import warnings

sys.path.insert(0, ".")
warnings.filterwarnings("ignore")

from app.db.session import create_db_and_tables, session_scope
from app.db.crud import create_session, get_recent_sessions, get_stats
from app.ml.scorer import SessionScorer
from app.ml.simulator import SessionSimulator
from app.schemas import SessionSummary, StatsResponse

N_SESSIONS = 25

def main():
    create_db_and_tables()
    scorer = SessionScorer()
    sim = SessionSimulator(seed=123)

    print(f"Generating, scoring, and storing {N_SESSIONS} simulated sessions...\n")
    with session_scope() as db:
        for _ in range(N_SESSIONS):
            features, true_label = sim.generate_session()
            result = scorer.score_row(features)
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

        recent = get_recent_sessions(db, limit=5)
        print("Most recent 5 sessions (via SessionSummary schema):")
        for r in recent:
            print(" ", SessionSummary.model_validate(r).model_dump(exclude={"features"} if False else None))

        stats = StatsResponse(**get_stats(db))
        print("\nStats after this run:")
        print(" ", stats.model_dump())

    assert stats.total_sessions >= N_SESSIONS, "row count sanity check failed"
    assert set(stats.by_class) <= set(scorer.class_names), "unexpected class label appeared"
    print("\n✓ All sanity checks passed.")


if __name__ == "__main__":
    main()