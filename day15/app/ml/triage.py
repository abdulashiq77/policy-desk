"""Ticket triage: classic ML classifier with quality gate, hash check, and human fallback."""

import csv
import hashlib
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline, make_pipeline

from app.evaluation import precision_recall_f1

MIN_MACRO_F1 = 0.75
REVIEW_BELOW = 0.4


def load_rows(path: Path) -> tuple[list[str], list[str]]:
    """Read (texts, categories) from a CSV file with 'text' and 'category' columns."""
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return [row["text"] for row in rows], [row["category"] for row in rows]


def build_pipeline() -> Pipeline:
    """Character 3-5 gram TF-IDF + LogisticRegression handles unseen wording well."""
    return make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True),
        LogisticRegression(C=5, max_iter=2000),
    )


def _score(truth: list[str], guesses: list[str]) -> dict[str, Any]:
    classes = sorted(set(truth))
    per_class: dict[str, dict[str, float]] = {}
    for label in classes:
        precision, recall, f1 = precision_recall_f1(truth, guesses, label)
        per_class[label] = {
            "precision": round(precision, 3),
            "recall": round(recall, 3),
            "f1": round(f1, 3),
        }
    pairs = list(zip(truth, guesses, strict=True))
    return {
        "rows": len(truth),
        "accuracy": round(sum(t == g for t, g in pairs) / len(truth), 3),
        "macro_f1": round(sum(c["f1"] for c in per_class.values()) / len(classes), 3),
        "per_class": per_class,
        "classes": classes,
        "confusion": [
            [sum(t == a and g == b for t, g in pairs) for b in classes] for a in classes
        ],
    }


def train(data: Path, holdout: Path, out: Path, seed: int = 42) -> dict[str, Any]:
    """Train triage model, gate promotion on holdout macro F1 and baseline, save model card."""
    train_x, train_y = load_rows(data)
    hold_x, hold_y = load_rows(holdout)
    data_sha256 = hashlib.sha256(data.read_bytes()).hexdigest()
    holdout_sha256 = hashlib.sha256(holdout.read_bytes()).hexdigest()

    split_tx, split_vx, split_ty, split_vy = train_test_split(
        train_x, train_y, test_size=0.2, random_state=seed, stratify=train_y
    )
    split_model = build_pipeline().fit(split_tx, split_ty)
    random_split = _score(split_vy, list(split_model.predict(split_vx)))

    model = build_pipeline().fit(train_x, train_y)
    holdout_report = _score(hold_y, list(model.predict(hold_x)))
    baseline_accuracy = round(max(Counter(hold_y).values()) / len(hold_y), 3)
    promoted = (
        holdout_report["macro_f1"] >= MIN_MACRO_F1
        and holdout_report["accuracy"] > baseline_accuracy
    )
    report: dict[str, Any] = {
        "training_rows": len(train_x),
        "data_sha256": data_sha256,
        "baseline_accuracy": baseline_accuracy,
        "random_split": random_split,
        "holdout": holdout_report,
        "promoted": promoted,
    }
    if promoted:
        out.mkdir(parents=True, exist_ok=True)
        model_file = out / "triage.joblib"
        joblib.dump(model, model_file)
        model_sha256 = hashlib.sha256(model_file.read_bytes()).hexdigest()
        card = {
            "seed": seed,
            "training_rows": len(train_x),
            "holdout_rows": len(hold_x),
            "data_sha256": data_sha256,
            "holdout_sha256": holdout_sha256,
            "model_sha256": model_sha256,
            "sklearn_version": sklearn.__version__,
            "min_macro_f1": MIN_MACRO_F1,
            "review_below": REVIEW_BELOW,
            "baseline_accuracy": baseline_accuracy,
            "random_split": random_split,
            "holdout": holdout_report,
        }
        (out / "model_card.json").write_text(
            json.dumps(card, indent=2) + "\n", encoding="utf-8"
        )
    return report


class Triage:
    """Verified joblib classifier wrapper with low-confidence human review fallback."""

    def __init__(self, folder: Path) -> None:
        card = json.loads((folder / "model_card.json").read_text(encoding="utf-8"))
        file = folder / "triage.joblib"
        # joblib unpickles arbitrary objects: verify SHA-256 against the model card first.
        if hashlib.sha256(file.read_bytes()).hexdigest() != card["model_sha256"]:
            raise RuntimeError("The model file does not match its model card.")
        self.model = joblib.load(file)

    def predict(self, text: str) -> tuple[str, float]:
        """Return (queue_or_needs_review, confidence)."""
        scores = self.model.predict_proba([text])[0]
        best = int(scores.argmax())
        confidence = float(scores[best])
        if confidence < REVIEW_BELOW:
            return "needs_review", confidence
        return str(self.model.classes_[best]), confidence


@lru_cache(maxsize=4)
def load_triage(folder: str = "var/model") -> Triage | None:
    """Load the promoted triage model if present and verified, else None."""
    path = Path(folder)
    if not (path / "triage.joblib").exists() or not (path / "model_card.json").exists():
        return None
    return Triage(path)
