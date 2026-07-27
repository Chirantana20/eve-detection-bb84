from pathlib import Path

import joblib
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler

DATA_PATH = Path(__file__).resolve().parent / "decoy_bb84_dataset.csv"
MODEL_PATH = Path(__file__).resolve().parent / "models" / "logistic_regression_model.joblib"


def load_dataset(path: Path = DATA_PATH) -> pd.DataFrame:
    df = pd.read_csv(path)
    if "label" not in df.columns:
        raise ValueError("The dataset must contain a 'label' column.")
    return df


def split_dataset(
    df: pd.DataFrame,
    validation_size: float = 0.15,
    test_size: float = 0.15,
    random_state: int = 42,
):
    if validation_size + test_size >= 1.0:
        raise ValueError("validation_size + test_size must be less than 1.0")

    train_df, temp_df = train_test_split(
        df,
        test_size=validation_size + test_size,
        stratify=df["label"],
        random_state=random_state,
    )
    val_df, test_df = train_test_split(
        temp_df,
        test_size=test_size / (validation_size + test_size),
        stratify=temp_df["label"],
        random_state=random_state,
    )
    return train_df, val_df, test_df


def train_model(df: pd.DataFrame):
    feature_columns = [
        col
        for col in df.columns
        if col not in {"label", "label_name"} and pd.api.types.is_numeric_dtype(df[col])
    ]
    train_df, val_df, test_df = split_dataset(df)

    label_encoder = LabelEncoder()
    y_train = label_encoder.fit_transform(train_df["label"])
    y_val = label_encoder.transform(val_df["label"])
    y_test = label_encoder.transform(test_df["label"])

    pipeline = Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            (
                "classifier",
                LogisticRegression(max_iter=5000, multi_class="auto", solver="lbfgs"),
            ),
        ]
    )

    pipeline.fit(train_df[feature_columns], y_train)

    val_pred = pipeline.predict(val_df[feature_columns])
    test_pred = pipeline.predict(test_df[feature_columns])

    val_accuracy = accuracy_score(y_val, val_pred)
    test_accuracy = accuracy_score(y_test, test_pred)

    print(f"Training samples: {len(train_df)}")
    print(f"Validation samples: {len(val_df)}")
    print(f"Test samples: {len(test_df)}")
    print(f"Validation accuracy: {val_accuracy:.4f}")
    print(f"Test accuracy: {test_accuracy:.4f}")

    return pipeline, val_accuracy, test_accuracy


def main():
    df = load_dataset()
    pipeline, _, _ = train_model(df)
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)
    print(f"Saved model to {MODEL_PATH}")


if __name__ == "__main__":
    main()
