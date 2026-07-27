"""
Scoring layer: wraps a trained model + its feature contract into one
object that both the FastAPI API and the standalone simulator script
can call without duplicating model-loading logic.
"""
import json
from pathlib import Path
from typing import Optional

import joblib
import numpy as np
import pandas as pd

from app.core.config import (
    CLASS_NAMES,
    DEFAULT_MODEL_NAME,
    FEATURE_COLUMNS_PATH,
    MODEL_REGISTRY,
    MODELS_DIR,
    THREAT_CLASSES,
)


class UnknownModelError(KeyError):
    pass


class SessionScorer:
    def __init__(self, model_name: str = DEFAULT_MODEL_NAME, models_dir: Optional[Path] = None):
        if model_name not in MODEL_REGISTRY:
            raise UnknownModelError(
                f"'{model_name}' is not registered. Known models: {list(MODEL_REGISTRY)}"
            )
        self.model_name = model_name
        entry = MODEL_REGISTRY[model_name]

        models_dir = models_dir or MODELS_DIR
        self.model = joblib.load(models_dir / entry["file"])
        self.is_pipeline = entry.get("is_pipeline", False)

        self.feature_cols: list[str] = json.loads(FEATURE_COLUMNS_PATH.read_text())
        self.class_names = CLASS_NAMES
        self.gamma_idx = self.class_names.index("gamma")
        self.normal_idx = self.class_names.index("normal")

        if self.model.n_features_in_ != len(self.feature_cols):
            raise ValueError(
                f"Model expects {self.model.n_features_in_} features but "
                f"feature_columns.json has {len(self.feature_cols)}."
            )

    def _to_matrix(self, df: pd.DataFrame) -> np.ndarray:
        missing = set(self.feature_cols) - set(df.columns)
        if missing:
            raise ValueError(
                f"Input is missing {len(missing)} expected feature columns, "
                f"e.g. {sorted(missing)[:5]}"
            )
        return df[self.feature_cols].to_numpy()

    def score_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Score every row of `df` (must contain all feature_cols).
        Returns a copy of `df` with prediction columns appended."""
        X = self._to_matrix(df)

        # `is_pipeline` models (like the uploaded logistic_regression one)
        # already include scaling internally — always call predict_proba
        # on raw features and let the model handle its own preprocessing.
        proba = self.model.predict_proba(X)
        pred_idx = proba.argmax(axis=1)

        pred_label = [self.class_names[i] for i in pred_idx]
        confidence = proba.max(axis=1)
        gamma_probability = proba[:, self.gamma_idx]

        out = df.copy()
        out["predicted_class"] = pred_label
        out["confidence"] = confidence
        out["gamma_probability"] = gamma_probability
        out["is_threat"] = [label in THREAT_CLASSES for label in pred_label]
        out["is_anomalous"] = [label != "normal" for label in pred_label]
        return out

    def score_row(self, feature_dict: dict) -> dict:
        """Score a single session. Returns a flat dict shaped to match
        app.db.crud.create_session's keyword arguments, plus a
        human-readable recommendation for display/logging."""
        df = pd.DataFrame([feature_dict])
        scored = self.score_dataframe(df)
        row = scored.iloc[0]

        result = {
            "model_used": self.model_name,
            "predicted_class": row["predicted_class"],
            "confidence": float(row["confidence"]),
            "gamma_probability": float(row["gamma_probability"]),
            "is_threat": bool(row["is_threat"]),
            "is_anomalous": bool(row["is_anomalous"]),
            "features": feature_dict,
        }
        result["recommendation"] = _recommend(result)
        return result


def _recommend(result: dict) -> str:
    if result["is_threat"]:
        return (
            "SECURITY ALERT: session flagged as eavesdropping (gamma). "
            "Abort key exchange and inspect channel immediately."
        )
    if result["predicted_class"] != "normal" and result["confidence"] >= 0.6:
        return (
            f"Device fault suspected ({result['predicted_class']}). "
            "Log for maintenance review; not a security incident."
        )
    if result["predicted_class"] != "normal":
        return (
            f"Low-confidence anomaly ({result['predicted_class']}, "
            f"conf={result['confidence']:.2f}). Flag for manual inspection."
        )
    return "Session looks normal."