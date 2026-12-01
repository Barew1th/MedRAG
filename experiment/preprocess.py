"""Validate records and split by cohort with a stable hash ordering."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from system.integrity import LABELS, validate_features

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "integrity"


def read_records(path):
    rows = []
    ids = set()
    with Path(path).open(encoding="utf-8-sig") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise ValueError("每行須是一個 JSON 物件")
                for key in ("id", "cohort"):
                    if not isinstance(row.get(key), str) or not row[key].strip():
                        raise ValueError(f"缺少 {key}")
                    row[key] = row[key].strip()
                if row["id"] in ids:
                    raise ValueError("id 重複")
                if row.get("label") not in LABELS:
                    raise ValueError(f"label 必須為 {LABELS}")
                features = validate_features(row)
                rows.append({"id": row["id"], "cohort": row["cohort"], "label": row["label"], **features})
                ids.add(row["id"])
            except ValueError as exc:
                raise ValueError(f"{path} 第 {line_no} 行：{exc}") from exc
    if not rows:
        raise ValueError(f"{path} 沒有樣本")
    return rows


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_records(path, rows):
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def split_records(rows, seed, test_cohorts):
    group_labels = defaultdict(set)
    for row in rows:
        group_labels[row["cohort"]].add(row["label"])
    if not 1 <= test_cohorts < len(group_labels):
        raise ValueError("至少需要一個訓練群組與一個測試群組")
    if any(labels != set(LABELS) for labels in group_labels.values()):
        raise ValueError("每一群組須包含兩種類別")
    ordered = sorted(group_labels, key=lambda group: hashlib.sha256(f"{seed}:{group}".encode()).hexdigest())
    held_out = set(ordered[:test_cohorts])
    train = [row for row in rows if row["cohort"] not in held_out]
    test = [row for row in rows if row["cohort"] in held_out]
    return train, test


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DATA_DIR / "raw.jsonl")
    parser.add_argument("--out-dir", type=Path, default=DATA_DIR / "processed")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--test-cohorts", type=int, default=3)
    args = parser.parse_args()

    train, test = split_records(read_records(args.input), args.seed, args.test_cohorts)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "seed": args.seed,
        "input_sha256": hashlib.sha256(args.input.read_bytes()).hexdigest(),
    }
    for split, rows in (("train", train), ("test", test)):
        write_records(args.out_dir / f"{split}.jsonl", rows)
        manifest[split] = {
            "rows": len(rows),
            "labels": dict(Counter(row["label"] for row in rows)),
            "cohorts": sorted({row["cohort"] for row in rows}),
        }
    write_json(args.out_dir / "splits.json", manifest)
    print(f"train={len(train)}, test={len(test)}")


if __name__ == "__main__":
    main()
