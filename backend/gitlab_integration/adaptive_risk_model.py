from pathlib import Path
from datetime import datetime, timezone
import json
import math

from river import forest


MODEL_DIR = Path(__file__).resolve().parent / "ml_data"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

MODEL_FILE = MODEL_DIR / "training_data.json"

FEATURE_NAMES = [
    "changed_files",
    "added_lines",
    "removed_lines",
    "code_findings",
    "security_findings",
    "high_code_findings",
    "high_security_findings",
]

ALLOWED_LABELS = {"normal", "medium", "high"}


class AdaptiveRiskModel:
    def __init__(self):
        self.model = forest.ARFClassifier(n_models=10, seed=42)
        self.training_examples = 0
        self.trained_mr_ids = set()
        self._load_training_data()

    def extract_features(self, features):
        if not isinstance(features, dict):
            raise ValueError("Features must be a dictionary.")

        result = {}

        for name in FEATURE_NAMES:
            value = features.get(name, 0)

            if isinstance(value, bool):
                raise ValueError(f"{name} must be a non-negative number.")

            try:
                number = float(value)
            except (TypeError, ValueError):
                raise ValueError(f"{name} must be a valid number.")

            if not math.isfinite(number) or number < 0:
                raise ValueError(f"{name} must be finite and non-negative.")

            result[name] = number

        return result

    def predict(self, features):
        self.extract_features(features)

        return {
            "prediction": None,
            "confidence": None,
            "model_status": "evaluation_required",
            "training_examples": self.training_examples,
            "message": (
                "Predictions are disabled until independent model "
                "evaluation and validation have been completed."
            ),
        }

    def learn(self, features, reviewed_priority, mr_id, review_source):
        if reviewed_priority not in ALLOWED_LABELS:
            raise ValueError("Invalid reviewed priority.")

        if not isinstance(mr_id, str) or not mr_id.strip():
            raise ValueError("A unique merge request ID is required.")

        if not isinstance(review_source, str) or not review_source.strip():
            raise ValueError("Review source is required.")

        mr_id = mr_id.strip()

        if mr_id in self.trained_mr_ids:
            raise ValueError("This merge request has already been trained.")

        x = self.extract_features(features)

        record = {
            "mr_id": mr_id,
            "features": x,
            "reviewed_priority": reviewed_priority,
            "review_source": review_source.strip(),
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
        }

        records = self._read_records()
        records.append(record)

        self._write_records(records)

        self.model.learn_one(x, reviewed_priority)
        self.trained_mr_ids.add(mr_id)
        self.training_examples += 1

        return {
            "status": "learned",
            "training_examples": self.training_examples,
        }

    def _read_records(self):
        if not MODEL_FILE.exists():
            return []

        records = json.loads(MODEL_FILE.read_text(encoding="utf-8"))

        if not isinstance(records, list):
            raise ValueError("Training data must be a JSON list.")

        return records

    def _write_records(self, records):
        temporary_file = MODEL_FILE.with_suffix(".tmp")

        temporary_file.write_text(
            json.dumps(records, indent=2),
            encoding="utf-8"
        )

        temporary_file.replace(MODEL_FILE)

    def _load_training_data(self):
        records = self._read_records()

        for record in records:
            mr_id = record.get("mr_id")
            label = record.get("reviewed_priority")
            review_source = record.get("review_source")

            if not isinstance(mr_id, str) or not mr_id.strip():
                raise ValueError("Training record has no valid MR ID.")

            if mr_id in self.trained_mr_ids:
                raise ValueError("Duplicate MR ID in training data.")

            if label not in ALLOWED_LABELS:
                raise ValueError("Invalid label in training data.")

            if not isinstance(review_source, str) or not review_source.strip():
                raise ValueError("Training record has no review source.")

            features = self.extract_features(record.get("features"))

            self.model.learn_one(features, label)
            self.trained_mr_ids.add(mr_id)
            self.training_examples += 1


adaptive_risk_model = AdaptiveRiskModel()
