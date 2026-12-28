"""Train a TF-IDF + LogisticRegression classifier for Vietnamese scam messages."""

import csv
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_CSV = Path(__file__).resolve().parent / "data" / "scam_messages_vi.csv"
MODEL_OUT = ROOT_DIR / "backend" / "app" / "models" / "message_model.joblib"


def main():
    if not DATA_CSV.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_CSV}. Run generate_datasets.py first.")

    texts, labels = [], []
    with DATA_CSV.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            texts.append(row["text"])
            labels.append(int(row["label"]))

    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=labels
    )

    pipeline = Pipeline(
        [
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=8000, sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=1000, C=2.0)),
        ]
    )
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    print("\n=== Vietnamese Scam Message Model Report ===")
    print(classification_report(y_test, y_pred, target_names=["Safe (0)", "Scam (1)"]))

    MODEL_OUT.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODEL_OUT)
    print(f"Saved trained message model to: {MODEL_OUT}")


if __name__ == "__main__":
    main()
