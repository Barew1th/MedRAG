"""Run a single file integrity assessment with the fitted model."""

import argparse
import json
from pathlib import Path

from system.integrity import FEATURES, MODEL_PATH, checksum_status, load_model, predict


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=MODEL_PATH)
    parser.add_argument("--origin", required=True, choices=FEATURES["origin"])
    parser.add_argument("--review", required=True, choices=FEATURES["review"])
    parser.add_argument("--file", type=Path)
    checksum = parser.add_mutually_exclusive_group(required=True)
    checksum.add_argument("--expected-sha256")
    checksum.add_argument("--checksum", choices=FEATURES["checksum"], help="使用已知的校驗結果")
    args = parser.parse_args()
    if args.expected_sha256 is not None and (not args.file or not args.expected_sha256.strip()):
        parser.error("--expected-sha256 須和 --file 一起提供")
    if args.file and args.expected_sha256 is None:
        parser.error("--file 須和 --expected-sha256 一起提供")
    try:
        status = args.checksum
        if args.expected_sha256 is not None:
            status = checksum_status(args.file.read_bytes(), args.expected_sha256)
        result = predict(load_model(args.model), {
            "origin": args.origin, "checksum": status, "review": args.review,
        })
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
