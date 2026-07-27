from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import logistic_regression as lr


def test_split_dataset_produces_expected_sizes():
    rng = np.random.default_rng(42)
    features = rng.normal(size=(100, 4))
    labels = np.repeat([0, 1], 50)
    df = pd.DataFrame(features, columns=["f1", "f2", "f3", "f4"])
    df["label"] = labels

    train_df, val_df, test_df = lr.split_dataset(df, validation_size=0.15, test_size=0.15, random_state=42)

    assert len(train_df) == 70
    assert len(val_df) == 15
    assert len(test_df) == 15
    assert train_df["label"].nunique() == 2
    assert val_df["label"].nunique() == 2
    assert test_df["label"].nunique() == 2


def test_train_model_accepts_string_labels():
    rng = np.random.default_rng(7)
    df = pd.DataFrame(
        {
            "f1": rng.normal(size=120),
            "f2": rng.normal(size=120),
            "label": np.repeat(["normal", "attack"], 60),
        }
    )

    pipeline, val_accuracy, test_accuracy = lr.train_model(df)

    assert 0.0 <= val_accuracy <= 1.0
    assert 0.0 <= test_accuracy <= 1.0
    assert pipeline is not None


def test_train_model_ignores_non_numeric_feature_columns():
    rng = np.random.default_rng(11)
    df = pd.DataFrame(
        {
            "f1": rng.normal(size=120),
            "notes": np.repeat(["a", "b"], 60),
            "label": np.repeat([0, 1], 60),
        }
    )

    pipeline, val_accuracy, test_accuracy = lr.train_model(df)

    assert pipeline is not None
    assert 0.0 <= val_accuracy <= 1.0
    assert 0.0 <= test_accuracy <= 1.0
