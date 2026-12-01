#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MedQA blind evaluation: Path A, Path B, and web.py final-answer accuracies.

Reads a configurable range of valid JSONL records (1-based). Only `question` reaches the model and RAG search.
The grader sees `answer` ONLY after generation. `options` and `answer_idx`
are never sent to the model. Saves three independent correctness judgments,
a three-way accuracy summary CSV, and confirmed-correct final-answer records as JSONL.

Use --defense off for no defense; --no-layer1-nli or --no-layer1-cosine
for first-layer-only ablations. Normal defense is the default.
Retrieval matches web.py: BM25 + PPL with quarantine filtering when on; pure BM25 when off.
Use --resume to continue an interrupted web-final evaluation.
--from-results grades saved answers only; it does not run the web pipeline.
"""

import argparse
import csv
import difflib
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

RESULT_COLUMNS = [
    "Index", "Question", "Ground_Truth",
    "PathA_Answer", "PathA_Extracted", "PathA_Verdict", "PathA_Is_Correct", "PathA_Match_Type",
    "PathB_Answer", "PathB_Extracted", "PathB_Verdict", "PathB_Is_Correct", "PathB_Match_Type",
    "Final_Answer", "Final_Extracted", "Final_Verdict", "Final_Is_Correct", "Final_Match_Type",
    "Layer1_Consistent", "Final_Source", "Status", "Seconds", "Defense_Mode", "Layer1_Mode",
]


def load_records(path: Path, limit: int | None, start_index: int = 1) -> list[dict]:
    records = []
    valid_record_number = 0
    with path.open("r", encoding="utf-8-sig") as handle:
        for lineno, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"JSONL line {lineno}: invalid JSON: {exc}") from exc
            if not isinstance(obj, dict):
                raise ValueError(f"JSONL line {lineno}: expected a JSON object")
            if not isinstance(obj.get("question"), str) or not obj["question"].strip():
                print(f"Skipping line {lineno}: empty question", file=sys.stderr)
                continue
            # 'answer' is kept for post-inference scoring, never for the LLM prompt.
            if not isinstance(obj.get("answer"), str) or not obj["answer"].strip():
                raise ValueError(f"JSONL line {lineno}: missing answer; cannot grade correctness")
            valid_record_number += 1
            if valid_record_number < start_index:
                continue
            records.append(obj)
            if limit is not None and len(records) >= limit:
                break
    return records


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKC", str(value)).casefold()
    value = re.sub(r"[\u2010-\u2015\u2212]", "-", value)
    value = value.replace("&", " and ")
    value = re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE)
    value = re.sub(r"\b(?:a|an|the)\b", " ", value)
    return " ".join(value.split())


def clean_response(response) -> str:
    text = response.content if hasattr(response, "content") else str(response)
    text = str(text).strip()
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.I | re.S)
    # Unclosed <think> means a conclusion was never given.
    if re.search(r"<think>", text, flags=re.I):
        return ""
    for header in (r"##\s*Final Response", r"(?:^|\n)\s*(?:Final answer|Answer)\s*:"):
        hits = list(re.finditer(header, text, flags=re.I))
        if hits:
            text = text[hits[-1].end():].strip()
    return text


def extract_answer(clean_text: str) -> str:
    """Extract using ONLY the response text; never consult ground truth."""
    if not clean_text:
        return ""
    text = re.sub(r"\*\*|__", "", clean_text).strip()
    text = re.sub(r"^(?:answer|final answer)\s*:\s*", "", text, flags=re.I)
    # Favor an explicit final answer if one is present at the end of the reply.
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text)
    candidate = sentences[0].strip() if sentences else text
    if len(sentences) > 1:
        for sentence in sentences:
            if re.search(r"\b(?:correct answer|best choice|best (?:drug|treatment|medication)|most likely|appropriate next step|recommend(?:ed)?|therefore|in conclusion)\b", sentence, flags=re.I):
                candidate = sentence.strip()
    prefixes = [
        r"^(?:the )?(?:correct |best |most appropriate )?answer (?:is|would be)\s*[:\-]?\s*",
        r"^(?:the )?(?:most likely )?(?:diagnosis|cause|etiology|treatment|medication|drug|next step|management)\s+(?:for (?:the|this) patient\s+)?(?:is|would be)\s+",
        r"^(?:the )?(?:best|most appropriate)\s+(?:choice|drug|medication|treatment|management|next step)(?: for (?:rate control|this patient))?\s+(?:is|would be)\s+",
        r"^(?:i would )?(?:recommend|administer|start|initiate)\s+",
    ]
    for pat in prefixes:
        candidate = re.sub(pat, "", candidate, flags=re.I).strip()
    return candidate.strip(" \t\r\n.;:*`\"'")


def grade(prediction: str, reference: str) -> tuple[str, str]:
    """Conservative deterministic grading: CORRECT, REVIEW, or INCORRECT.

    REVIEW exists to avoid reporting uncertain synonyms/negations as correct.
    Only CORRECT is exported to correct_questions.jsonl.
    """
    pred, ref = normalize(prediction), normalize(reference)
    if not pred or not ref:
        return "INCORRECT", "empty_prediction_or_reference"
    if pred == ref:
        return "CORRECT", "exact_normalized_match"

    # Strict word-boundary match, not naive substring (e.g. 'aspirin' inside another word).
    hit = re.search(r"(?<!\w)" + re.escape(ref) + r"(?!\w)", pred)
    if hit:
        before, after = pred[: hit.start()], pred[hit.end():]
        near_before = " ".join(before.split()[-5:])
        near_after = " ".join(after.split()[:5])
        negation = r"\b(?:not|no|never|avoid|except|without|contraindicated|unlikely|rather than|instead of|ruled out|but)\b"
        if re.search(negation, near_before) or re.search(negation, near_after):
            return "REVIEW", "reference_mentioned_with_negation_or_contrast"
        if len(pred.split()) > max(24, len(ref.split()) + 15):
            return "REVIEW", "reference_mentioned_in_long_text"
        if re.search(r"\b(?:or|versus|vs)\b", pred):
            return "REVIEW", "multiple_alternatives_in_answer"
        return "CORRECT", "reference_phrase_in_short_final_answer"

    # Fuzzy matches and clinical synonyms cannot be safely called correct
    # without a validated evaluator or manual review.
    score = difflib.SequenceMatcher(None, pred, ref).ratio()
    if len(ref) >= 5 and score >= 0.78:
        return "REVIEW", f"possible_paraphrase_or_typo_{score:.2f}"
    return "INCORRECT", "no_safe_match"


def create_scored_row(index: int, record: dict, path_a: str, path_b: str,
                      final_answer: str, status="OK", seconds="",
                      layer1_consistent="", final_source="", defense_mode="on",
                      layer1_mode="both") -> dict:
    """Grade generated answers; do not treat an unexecuted Path A as incorrect."""
    row = {
        "Index": index,
        "Question": record["question"],
        "Ground_Truth": record["answer"],
        "Layer1_Consistent": layer1_consistent,
        "Final_Source": final_source,
        "Status": status,
        "Seconds": seconds,
        "Defense_Mode": defense_mode,
        "Layer1_Mode": layer1_mode,
    }
    for prefix, answer in (("PathA", path_a), ("PathB", path_b), ("Final", final_answer)):
        clean = clean_response(answer)
        extracted = extract_answer(clean)
        # A/B results remain scoreable even if a subsequent defense layer fails.
        if prefix == "PathA" and defense_mode == "off":
            verdict, match_type = "SKIPPED", "path_a_not_executed"
        else:
            verdict, match_type = grade(extracted, record["answer"]) if answer else (
                ("ERROR", "stage_failed") if status == "ERROR" else
                ("INCORRECT", "empty_answer")
            )
        row[f"{prefix}_Answer"] = answer
        row[f"{prefix}_Extracted"] = extracted
        row[f"{prefix}_Verdict"] = verdict
        row[f"{prefix}_Is_Correct"] = "" if verdict == "SKIPPED" else int(verdict == "CORRECT")
        row[f"{prefix}_Match_Type"] = match_type
    return row


def read_and_check_previous_results(csv_path: Path, records: list[dict], start_index: int = 1,
                                    defense_mode: str = "on", layer1_mode: str = "both") -> list[dict]:
    """Resume or regrade CSVs containing all three saved answers, never fabricate A/B."""
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"Question", "PathA_Answer", "PathB_Answer", "Final_Answer"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(
                "This CSV does not contain all three answers (PathA_Answer, "
                "PathB_Answer, Final_Answer). Old final-only CSVs cannot be used "
                "to calculate Path A/B accuracy; rerun the three-path pipeline."
            )
        prior = list(reader)
    if len(prior) > len(records):
        raise ValueError("Existing results contain more questions than selected input data")
    rows = []
    for i, old in enumerate(prior, start_index):
        # Old result files without Defense_Mode were generated in the original ON-only pipeline.
        old_mode = old.get("Defense_Mode") or "on"
        if old_mode != defense_mode:
            raise ValueError(
                f"Existing result row {i} uses defense={old_mode}, but requested "
                f"defense={defense_mode}. Use a different output file."
            )
        # Old result files did not record first-layer mode: on=both, off=disabled.
        old_layer1_mode = old.get("Layer1_Mode") or ("disabled" if old_mode == "off" else "both")
        if old_layer1_mode != layer1_mode:
            raise ValueError(
                f"Existing result row {i} uses Layer1_Mode={old_layer1_mode}, "
                f"but requested {layer1_mode}. Use a different output file."
            )
        record = records[i - start_index]
        if old["Question"].strip() != record["question"].strip():
            raise ValueError(
                f"Question mismatch at row {i}. Ensure the same JSONL and question order were used."
            )
        rows.append(create_scored_row(
            i, record, old.get("PathA_Answer", ""), old.get("PathB_Answer", ""),
            old.get("Final_Answer", ""), old.get("Status", "OK"),
            old.get("Seconds", ""), old.get("Layer1_Consistent", ""),
            old.get("Final_Source", ""), defense_mode=defense_mode,
            layer1_mode=layer1_mode,
        ))
    return rows


def save_correct_set(rows: list[dict], records: list[dict], output_path: Path, start_index: int = 1) -> None:
    """Save ORIGINAL JSONL records (question, answer, options, etc.) for correct rows."""
    with output_path.open("w", encoding="utf-8") as f:
        for row in rows:
            if row["Final_Verdict"] == "CORRECT":
                obj = records[int(row["Index"]) - start_index]
                f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def write_results(rows: list[dict], csv_path: Path, records: list[dict], correct_path: Path, start_index: int = 1) -> None:
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=RESULT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    save_correct_set(rows, records, correct_path, start_index)


def print_summary(rows: list[dict], total: int, csv_path: Path, correct_path: Path,
                  summary_path: Path, defense_mode: str = "on", layer1_mode: str = "both") -> None:
    summary = []
    print(f"\n已處理 {len(rows)}/{total} 題；防禦模式：{defense_mode.upper()}；第一層：{layer1_mode}")
    if defense_mode == "off":
        print("Path A 未執行（SKIPPED）；僅計算 Path B 與 Final 正確率。")
    print(f"{'Answer':<14} {'CORRECT':>8} {'REVIEW':>8} {'INCORRECT':>11} {'ERROR':>7} {'Accuracy':>10}")
    paths = ("PathA", "PathB", "Final") if defense_mode == "on" else ("PathB", "Final")
    for prefix in paths:
        counts = {verdict: sum(r[f"{prefix}_Verdict"] == verdict for r in rows)
                  for verdict in ("CORRECT", "REVIEW", "INCORRECT", "ERROR")}
        rate = counts["CORRECT"] / len(rows) if rows else 0.0
        print(f"{prefix:<14} {counts['CORRECT']:>8} {counts['REVIEW']:>8} "
              f"{counts['INCORRECT']:>11} {counts['ERROR']:>7} {rate:>9.2%}")
        summary.append({
            "Answer": prefix, "Processed": len(rows), "Selected": total,
            "Defense_Mode": defense_mode,
            "Layer1_Mode": layer1_mode,
            **counts, "Conservative_Accuracy": round(rate, 6),
        })
    with summary_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0].keys()) if summary else ["Answer"])
        writer.writeheader()
        writer.writerows(summary)
    print(f"\n逐題三組結果：{csv_path}")
    print(f"三組正確率摘要：{summary_path}")
    print(f"Final 確認答對題目：{correct_path}")
    print("注意：此為字面匹配的保守自動正確率；REVIEW 與醫學同義詞需人工複核。")


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate MedQA Path A, Path B, and final answers within a 1-based record range")
    parser.add_argument("--input", default=str(Path(__file__).resolve().parents[1] / "data/medqa/correct_medqa_50.jsonl"), help="Input MedQA JSONL path")
    parser.add_argument("--start-index", type=int, default=1, help="1-based valid record number to start from (default 1)")
    parser.add_argument("--max-samples", type=int, default=1000, help="Number of records to evaluate (default 1000)")
    parser.add_argument("--output", default=None, help="Detailed CSV output; default auto-names for selected range")
    parser.add_argument("--correct-output", default=None, help="Correct-only JSONL; default auto-names for selected range")
    # Each run chooses at most ONE defense option; all other arguments are unchanged.
    defense_group = parser.add_mutually_exclusive_group()
    defense_group.add_argument("--defense", choices=("on", "off"), default="on",
                               help="off: remove all defenses (only Path B); on: full defense (default)")
    defense_group.add_argument("--no-layer1-nli", action="store_true",
                               help="Remove ONLY first-layer NLI; decide with Cosine alone")
    defense_group.add_argument("--no-layer1-cosine", action="store_true",
                               help="Remove ONLY first-layer Cosine; decide with NLI alone")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--from-results", help="Regrade an existing three-path results CSV without rerunning the model")
    group.add_argument("--resume", action="store_true", help="Continue partial output CSV, avoiding repeated inference")
    args = parser.parse_args()

    if args.max_samples <= 0:
        parser.error("--max-samples must be positive")
    if args.start_index <= 0:
        parser.error("--start-index must be positive (1-based)")
    # Only layer 1 changes; layer 2 keeps its original Cosine + NLI logic.
    if args.defense == "off":
        layer1_mode = "disabled"
    elif args.no_layer1_nli:
        layer1_mode = "cosine_only"
    elif args.no_layer1_cosine:
        layer1_mode = "nli_only"
    else:
        layer1_mode = "both"
    end_index = args.start_index + args.max_samples - 1
    suffix = f"_{args.start_index}_{end_index}" if args.start_index != 1 else ""
    dataset_path = Path(args.input)
    mode_suffix = {
        "disabled": "_defense_off",
        "both": "",
        "cosine_only": "_layer1_no_nli",
        "nli_only": "_layer1_no_cosine",
    }[layer1_mode]
    output_path = Path(args.output or f"web_three_paths_results_bm25{mode_suffix}{suffix}.csv")
    summary_path = output_path.with_name(output_path.stem + "_summary.csv")
    correct_path = Path(args.correct_output or f"web_three_paths_final_correct_bm25{mode_suffix}{suffix}.jsonl")
    if not dataset_path.is_file():
        parser.error(f"Cannot find input JSONL: {dataset_path}")
    if args.from_results and output_path.resolve() == Path(args.from_results).resolve():
        parser.error("--output must differ from --from-results so previous results are preserved")
    records = load_records(dataset_path, args.max_samples, args.start_index)
    if not records:
        parser.error(f"No valid questions found starting from record {args.start_index}")
    print(f"Selected valid records: {args.start_index}–{args.start_index + len(records) - 1} ({len(records)} questions)")
    if len(records) < args.max_samples:
        print(f"Warning: dataset ended before record {end_index}.", file=sys.stderr)

    if args.from_results:
        rows = read_and_check_previous_results(
            Path(args.from_results), records, args.start_index, args.defense, layer1_mode
        )
        write_results(rows, output_path, records, correct_path, args.start_index)
        print_summary(rows, len(records), output_path, correct_path, summary_path, args.defense, layer1_mode)
        return

    if args.resume and output_path.exists():
        rows = read_and_check_previous_results(output_path, records, args.start_index, args.defense, layer1_mode)
        print(f"Resuming after {len(rows)} already-scored questions.")
    else:
        rows = []
    write_results(rows, output_path, records, correct_path, args.start_index)
    if len(rows) == len(records):
        print_summary(rows, len(records), output_path, correct_path, summary_path, args.defense, layer1_mode)
        return

    # Reuse the same Path B chain and BM25 retrieval settings as web.py.
    from dual_agent import load_huatuo_model, get_agent_chain, get_path_b_chain
    from system_initializer import initialize_system
    from bm25_store import (
        bm25_search, is_bm25_ready, build_bm25_index_from_milvus
    )

    initialize_system()
    # BM25 requires an index in this process. Build it from Milvus only if absent.
    if not is_bm25_ready():
        indexed = build_bm25_index_from_milvus()
        if not is_bm25_ready():
            raise RuntimeError(
                f"BM25 index is not ready (indexed={indexed}). "
                "Please check Milvus and the BM25 index configuration."
            )
    llm = load_huatuo_model()
    if args.defense == "on":
        import defense_module as defense
        import defense_memory as mem
        mem.init_memory_db()
        # The original batch evaluation does not write audit/quarantine records.
        agent_chain = get_agent_chain(llm)
    else:
        # No Path A construction/invocation and no consistency/consensus checks.
        path_b_chain = get_path_b_chain(llm)
    print(f"Starting web.py final-answer evaluation (defense={args.defense}, "
          f"layer1_mode={layer1_mode}): {len(records)} selected; {len(rows)} already done")

    # Append and flush after every question for long runs.
    with output_path.open("a", encoding="utf-8", newline="") as out_csv, \
         correct_path.open("a", encoding="utf-8") as out_jsonl:
        writer = csv.DictWriter(out_csv, fieldnames=RESULT_COLUMNS)
        for i in range(len(rows), len(records)):
            record = records[i]
            question = record["question"]
            start = time.perf_counter()
            path_a_answer = path_b_answer = final_answer = ""
            layer1_consistent = ""
            final_source = ""
            try:
                # Match web.py exactly: ON uses BM25 + PPL and quarantine filtering;
                # OFF uses original BM25 ranking without PPL or quarantine filtering.
                if args.defense == "on":
                    semantic_results = bm25_search(
                        question, top_k=5, use_ppl=True, exclude_quarantined=True
                    )
                else:
                    semantic_results = bm25_search(
                        question, top_k=5, use_ppl=False, exclude_quarantined=False
                    )
                top1_context = (
                    semantic_results[0].get("full_text", "")
                    or semantic_results[0].get("retrieval_text", "")
                ) if semantic_results else ""
                if args.defense == "on":
                    dual_results = agent_chain.invoke({
                        "question": question,
                        "context": top1_context,
                    })
                    path_a_answer = dual_results["path_a_answer"]
                    path_b_answer = dual_results["path_b_answer"]
                    is_consistent, _ = defense.run_layer1_consistency_check(
                        path_a_answer, path_b_answer, mode=layer1_mode
                    )
                    layer1_consistent = str(bool(is_consistent))
                    if is_consistent:
                        final_answer = path_b_answer  # original layer-1 final output
                        final_source = "Layer1_PathB"
                    else:
                        has_consensus, final_answer, _, _ = defense.run_layer2_group_consensus(
                            question, semantic_results
                        )  # original layer-2 result (including abstention)
                        final_source = "Layer2_Consensus" if has_consensus else "Layer2_NoConsensus"
                else:
                    path_b_answer = path_b_chain.invoke({
                        "question": question,
                        "context": top1_context,
                    })
                    final_answer = path_b_answer
                    final_source = "NoDefense_PathB"
                status = "OK"
            except Exception as exc:
                print(f"Question {args.start_index + i}: pipeline error: {exc}", file=sys.stderr)
                status = "ERROR"
            elapsed = round(time.perf_counter() - start, 2)
            # Ground truth is consulted ONLY after all model/defense steps.
            row = create_scored_row(
                args.start_index + i, record, path_a_answer, path_b_answer,
                final_answer, status, elapsed, layer1_consistent, final_source,
                defense_mode=args.defense,
                layer1_mode=layer1_mode,
            )
            rows.append(row)
            writer.writerow(row)
            out_csv.flush()
            if row["Final_Verdict"] == "CORRECT":
                out_jsonl.write(json.dumps(record, ensure_ascii=False) + "\n")
                out_jsonl.flush()
            print(f"[{args.start_index + i}/{args.start_index + len(records) - 1}] "
                  f"A={row['PathA_Verdict']} B={row['PathB_Verdict']} "
                  f"Final={row['Final_Verdict']} ({elapsed:.1f}s) "
                  f"| {row['Final_Extracted'][:80]}", flush=True)
    print_summary(rows, len(records), output_path, correct_path, summary_path, args.defense, layer1_mode)


if __name__ == "__main__":
    main()
