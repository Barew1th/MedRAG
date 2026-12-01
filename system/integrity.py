"""Categorical evidence classifier shared by the CLI and both web interfaces."""

import hashlib
import json
import math
import re
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "integrity_nb.json"
LABELS = ("benign", "malicious")
FEATURES = {
    "origin": ("verified", "unverified", "unknown"),
    "checksum": ("match", "mismatch", "unavailable"),
    "review": ("approved", "pending", "rejected"),
}
ALGORITHM = "categorical_naive_bayes"
VERSION = 1
THRESHOLD = 0.5


def validate_features(values):
    return {key: validate_category(key, values.get(key)) for key in FEATURES}


def validate_category(key, value):
    if value not in FEATURES[key]:
        raise ValueError(f"{key} 必須是 {' / '.join(FEATURES[key])}")
    return value


def checksum_status(content, expected_sha256):
    expected = expected_sha256.strip().lower()
    if not expected:
        return "unavailable"
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("SHA-256 預期值必須是 64 個十六進位字元")
    return "match" if hashlib.sha256(content).hexdigest() == expected else "mismatch"


def load_model(path=MODEL_PATH):
    with Path(path).open(encoding="utf-8") as handle:
        model = json.load(handle)
    try:
        if model["schema_version"] != VERSION or model["algorithm"] != ALGORITHM:
            raise ValueError("模型格式或演算法不相容")
        for label in LABELS:
            numbers = [model["log_priors"][label]]
            for key, categories in FEATURES.items():
                numbers.extend(model["log_likelihoods"][label][key][value] for value in categories)
            if not all(math.isfinite(number) and number <= 0 for number in numbers):
                raise ValueError("模型參數必須為有限且非正的對數機率")
    except (KeyError, TypeError) as exc:
        raise ValueError("模型參數缺少必要欄位或型別錯誤") from exc
    return model


def predict(model, values):
    features = validate_features(values)
    scores = {}
    for label in LABELS:
        likelihoods = model["log_likelihoods"][label]
        scores[label] = model["log_priors"][label] + sum(
            likelihoods[key][value] for key, value in features.items()
        )
    anchor = max(scores.values())
    weights = {label: math.exp(score - anchor) for label, score in scores.items()}
    score = weights["malicious"] / sum(weights.values())
    return {
        "label": "malicious" if score >= THRESHOLD else "benign",
        "malicious_score": score,
        "features": features,
    }
