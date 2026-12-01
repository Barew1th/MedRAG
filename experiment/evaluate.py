"""Evaluate the fitted model on held-out cohorts."""

import argparse
import hashlib
from collections import Counter
from pathlib import Path

from experiment.preprocess import DATA_DIR, ROOT, read_records, write_json, write_records
from system.integrity import MODEL_PATH, THRESHOLD, load_model, predict


def ratio(numerator, denominator):
    return numerator / denominator if denominator else 0.0


def metrics(rows):
    counts = Counter((row["actual"], row["predicted"]) for row in rows)
    tn = counts["benign", "benign"]
    fp = counts["benign", "malicious"]
    fn = counts["malicious", "benign"]
    tp = counts["malicious", "malicious"]
    return {
        "samples": len(rows),
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
        "accuracy": ratio(tp + tn, len(rows)),
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", type=Path, default=DATA_DIR / "processed/test.jsonl")
    parser.add_argument("--model", type=Path, default=MODEL_PATH)
    parser.add_argument("--report-dir", type=Path, default=ROOT / "reports")
    args = parser.parse_args()

    model = load_model(args.model)
    rows = read_records(args.test)
    cohorts = {row["cohort"] for row in rows}
    overlap = cohorts.intersection(model["training_cohorts"])
    if overlap:
        parser.error(f"測試集含有訓練群組：{', '.join(sorted(overlap))}")

    predictions = []
    for row in rows:
        result = predict(model, row)
        predictions.append({
            "id": row["id"], "cohort": row["cohort"], "actual": row["label"],
            "predicted": result["label"], "malicious_score": result["malicious_score"],
        })

    summary = {
        "model_sha256": hashlib.sha256(args.model.read_bytes()).hexdigest(),
        "test_sha256": hashlib.sha256(args.test.read_bytes()).hexdigest(),
        "threshold": THRESHOLD,
        "overall": metrics(predictions),
        "by_cohort": {
            cohort: metrics([row for row in predictions if row["cohort"] == cohort])
            for cohort in sorted(cohorts)
        },
    }
    write_json(args.report_dir / "integrity_metrics.json", summary)
    write_records(args.report_dir / "integrity_predictions.jsonl", predictions)
    print(summary["overall"])


if __name__ == "__main__":
    main()
