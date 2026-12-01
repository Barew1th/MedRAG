"""Estimate class priors and categorical likelihoods from the training split."""

import argparse
import hashlib
import math
from collections import Counter
from pathlib import Path

from experiment.preprocess import DATA_DIR, read_records, write_json
from system.integrity import ALGORITHM, FEATURES, LABELS, MODEL_PATH, VERSION


def fit(rows, alpha, training_sha256):
    counts = Counter(row["label"] for row in rows)
    if any(not counts[label] for label in LABELS):
        raise ValueError("訓練集須包含兩種類別")
    priors = {}
    likelihoods = {}
    for label in LABELS:
        priors[label] = math.log((counts[label] + alpha) / (len(rows) + alpha * len(LABELS)))
        likelihoods[label] = {}
        for key, categories in FEATURES.items():
            distribution = Counter(row[key] for row in rows if row["label"] == label)
            denominator = counts[label] + alpha * len(categories)
            likelihoods[label][key] = {
                value: math.log((distribution[value] + alpha) / denominator)
                for value in categories
            }
    return {
        "algorithm": ALGORITHM,
        "schema_version": VERSION,
        "alpha": alpha,
        "training_sha256": training_sha256,
        "training_counts": dict(counts),
        "training_cohorts": sorted({row["cohort"] for row in rows}),
        "log_priors": priors,
        "log_likelihoods": likelihoods,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, default=DATA_DIR / "processed/train.jsonl")
    parser.add_argument("--model", type=Path, default=MODEL_PATH)
    parser.add_argument("--alpha", type=float, default=1.0)
    args = parser.parse_args()
    if not math.isfinite(args.alpha) or args.alpha <= 0:
        parser.error("--alpha 必須為有限正數")
    model = fit(read_records(args.train), args.alpha, hashlib.sha256(args.train.read_bytes()).hexdigest())
    write_json(args.model, model)
    print(f"已儲存 {sum(model['training_counts'].values())} 筆資料訓練的模型：{args.model}")


if __name__ == "__main__":
    main()
