"""
Shared configuration.

Both the FastAPI app and the standalone simulator script import this,
so they always agree on where the database and model files live —
that matters because they run as separate processes.
"""
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent

DB_PATH = BACKEND_DIR / "qkd_monitor.db"
DATABASE_URL = f"sqlite:///{DB_PATH}"

MODELS_DIR = BACKEND_DIR / "models"
DATA_DIR = BACKEND_DIR / "data"
HOLDOUT_SESSIONS_PATH = DATA_DIR / "holdout_sessions.csv"
FEATURE_COLUMNS_PATH = DATA_DIR / "feature_columns.json"

DEFAULT_MODEL_NAME = "logistic_regression"

# Registry of available trained models. `file` is relative to MODELS_DIR.
# `is_pipeline` = True means scaling (or any other preprocessing) is baked
# into the saved object itself, so the scorer should call predict/predict_proba
# directly on raw features — no separate scaler.joblib to load or apply.
MODEL_REGISTRY = {
    "logistic_regression": {
        "file": "logistic_regression_model.joblib",
        "is_pipeline": True,
        "reported_accuracy": 0.82,  # from the user, will be updated as the model improves
    },
}

# Class index -> label mapping.
# Verified empirically against the dataset's own `label` column (see
# holdout confusion check) — this is NOT alphabetical ordering, it's the
# dataset's native numeric encoding: normal=0, delta1=1, delta3=2,
# theta1=3, theta2=4, lambda_=5, Pap=6, tau_dt=7, Delta_eta=8, gamma=9.
# Re-verify this any time a new model file is dropped in, since a wrong
# mapping here silently mislabels `gamma`, the one class that actually
# matters for security.
CLASS_NAMES = [
    "normal",
    "delta1",
    "delta3",
    "theta1",
    "theta2",
    "lambda_",
    "Pap",
    "tau_dt",
    "Delta_eta",
    "gamma",
]

# Only 'gamma' (Eve) is an actual security threat; the rest are device faults.
THREAT_CLASSES = {"gamma"}

# How often the standalone simulator emits a new scored session, in seconds.
SIMULATION_INTERVAL_SECONDS = 4

# Class-sampling weights for the simulator, so the demo isn't uniformly
# random — mostly normal traffic with occasional faults and rarer attacks.
SIMULATION_CLASS_WEIGHTS = {
    "normal": 0.55,
    "gamma": 0.08,
    "delta1": 0.05,
    "delta3": 0.05,
    "theta1": 0.05,
    "theta2": 0.05,
    "lambda_": 0.05,
    "Pap": 0.04,
    "tau_dt": 0.04,
    "Delta_eta": 0.04,
}