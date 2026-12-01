"""Generate inert integrity metadata for fictional document intake batches."""

import argparse
import random
from pathlib import Path

from experiment.preprocess import DATA_DIR, write_records
from system.integrity import FEATURES, LABELS

# Conditional evidence frequencies used only to synthesize benchmark records.
WEIGHTS = {
    "benign": [(82, 5, 13), (80, 3, 17), (81, 17, 2)],
    "malicious": [(14, 66, 20), (10, 70, 20), (9, 36, 55)],
}
COHORTS = 12
ROWS_PER_LABEL = 20


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=924)
    parser.add_argument("--output", type=Path, default=DATA_DIR / "raw.jsonl")
    args = parser.parse_args()
    rng = random.Random(args.seed)
    rows = []
    for number in range(1, COHORTS + 1):
        cohort = f"intake-{number:02}"
        batch = []
        for label in LABELS:
            distributions = [
                [max(1, weight + rng.randint(-10, 10)) for weight in weights]
                for weights in WEIGHTS[label]
            ]
            for _ in range(ROWS_PER_LABEL):
                features = {
                    key: rng.choices(categories, weights=weights)[0]
                    for (key, categories), weights in zip(FEATURES.items(), distributions)
                }
                batch.append({"cohort": cohort, "label": label, **features})
        rng.shuffle(batch)
        for index, row in enumerate(batch, 1):
            rows.append({"id": f"{cohort}-{index:03}", **row})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_records(args.output, rows)
    print(f"已產生 {len(rows)} 筆合成中繼資料")


if __name__ == "__main__":
    main()
