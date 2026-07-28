"""
Session simulator: stands in for a live BB84 channel by replaying
sessions from a held-out sample of the dataset. Sessions are picked
with weighted class probabilities so a demo run mostly shows normal
traffic with occasional faults and rarer eavesdropping attempts,
rather than a uniform random mix of all 10 classes.

Note: this samples from the same overall dataset the uploaded model
may have trained on — it's a stand-in for "new sessions arriving live",
not a rigorous held-out test set for accuracy evaluation.
"""
import random
from pathlib import Path
from typing import Optional

import pandas as pd

from app.core.config import HOLDOUT_SESSIONS_PATH, SIMULATION_CLASS_WEIGHTS


class SessionSimulator:
    def __init__(self, holdout_path: Optional[Path] = None, seed: Optional[int] = None):
        holdout_path = holdout_path or HOLDOUT_SESSIONS_PATH
        self._df = pd.read_csv(holdout_path)
        self._feature_cols = [c for c in self._df.columns if c not in ("label", "label_name")]

        # Only keep weight entries for classes actually present in the data.
        available = set(self._df["label_name"].unique())
        weights = {k: v for k, v in SIMULATION_CLASS_WEIGHTS.items() if k in available}
        missing = set(SIMULATION_CLASS_WEIGHTS) - available
        if missing:
            raise ValueError(f"Holdout data is missing rows for classes: {missing}")

        self._classes = list(weights.keys())
        self._weights = list(weights.values())
        self._rng = random.Random(seed)
        self._class_rows = {
            label: self._df[self._df["label_name"] == label].reset_index(drop=True)
            for label in self._classes
        }
        self._class_positions = {label: 0 for label in self._classes}

    def generate_session(self) -> tuple[dict, str]:
        """Pick one session, weighted by SIMULATION_CLASS_WEIGHTS.
        Returns (feature_dict, true_label)."""
        chosen_class = self._rng.choices(self._classes, weights=self._weights, k=1)[0]
        candidates = self._class_rows[chosen_class]
        position = self._class_positions[chosen_class]
        row = candidates.iloc[position]

        # Advance before returning so the final row is never repeated forever.
        # Modulo wraps each class back to its first held-out row indefinitely.
        self._class_positions[chosen_class] = (position + 1) % len(candidates)

        features = {col: float(row[col]) for col in self._feature_cols}
        true_label = row["label_name"]
        return features, true_label
