"""Batch-import pre-chunked medical JSONL files into Milvus and rebuild BM25."""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
from pathlib import Path

from text_normalization import normalize_metadata_value, normalize_text

DEFAULT_BATCH_SIZE = 100


def _infer_document_id(chunk_id: str) -> str:
    match = re.match(r"^(NBK\d+)", chunk_id, flags=re.IGNORECASE)
    return match.group(1).upper() if match else ""


def normalize_jsonl_chunk(data: dict) -> dict | None:
    """Convert one cleaner JSONL row to the fields expected by vector_store.py."""
    if not isinstance(data, dict):
        return None

    content = normalize_text(
        data.get("content")
        or data.get("retrieval_text")
        or data.get("full_text")
        or ""
    )
    if not content:
        return None

    chunk_id = normalize_metadata_value(data.get("chunk_id"))
    if not chunk_id:
        return None

    return {
        "chunk_id": chunk_id,
        "document_id": normalize_metadata_value(
            data.get("document_id") or _infer_document_id(chunk_id)
        ).upper(),
        "parent_id": normalize_metadata_value(data.get("parent_id")),
        "type": normalize_metadata_value(
            data.get("chunk_type") or data.get("type") or "jsonl_import"
        ),
        "status": normalize_metadata_value(data.get("status") or "active").lower(),
        "title": normalize_metadata_value(data.get("title")),
        "section": normalize_metadata_value(data.get("section")),
        "subsection": normalize_metadata_value(data.get("subsection")),
        "retrieval_text": content,
        "answer": normalize_text(data.get("answer")),
        "full_text": normalize_text(data.get("full_text") or content),
    }


def _insert_batch(chunks: list[dict], totals: dict, insert_fn) -> None:
    if not chunks:
        return
    if insert_fn is None:
        chunks.clear()
        return
    result = insert_fn(chunks)
    totals["inserted"] += int(result.get("inserted", 0))
    totals["skipped_duplicate"] += int(result.get("skipped", 0))
    chunks.clear()


def batch_import_jsonl(
    folder_path: str,
    batch_size: int = DEFAULT_BATCH_SIZE,
    rebuild_collection: bool = False,
    dry_run: bool = False,
) -> dict:
    """
    Import every *.jsonl directly under folder_path.

    Existing old-schema collections are rejected unless rebuild_collection=True.
    Rebuilding drops only the Milvus collection; defense_memory.db is retained.
    """
    if batch_size < 1:
        raise ValueError("batch_size 必須大於 0")

    folder = Path(folder_path)
    if not folder.is_dir():
        raise FileNotFoundError(f"找不到資料夾：{folder.resolve()}")

    jsonl_files = [
        Path(path)
        for path in sorted(glob.glob(str(folder / "*.jsonl")))
        if os.path.getsize(path) > 0
    ]
    if not jsonl_files:
        raise FileNotFoundError(f"{folder.resolve()} 沒有非空的 JSONL 檔案")

    insert_fn = None
    build_bm25_fn = None
    if not dry_run:
        from bm25_store import build_bm25_index_from_milvus
        from vector_store import clear_collection, has_extended_metadata_schema, insert_chunks

        if rebuild_collection:
            print("⚠️ 已收到 --rebuild-collection：只重建 Milvus collection，保留 defense_memory.db。")
            clear_collection()
        elif not has_extended_metadata_schema():
            raise RuntimeError(
                "目前 rag_vector.db 是舊版 schema，無法保存 document_id/parent_id/章節 metadata。"
                "請先備份 rag_vector.db，再加上 --rebuild-collection 重新執行。"
            )
        insert_fn = insert_chunks
        build_bm25_fn = build_bm25_index_from_milvus

    totals = {
        "files": len(jsonl_files),
        "valid_rows": 0,
        "invalid_rows": 0,
        "duplicate_chunk_ids": 0,
        "inserted": 0,
        "skipped_duplicate": 0,
        "bm25_count": 0,
    }
    pending: list[dict] = []
    seen_chunk_ids: set[str] = set()

    print(f"🔍 找到 {len(jsonl_files)} 個非空 JSONL 檔案。")
    for file_path in jsonl_files:
        file_valid = 0
        file_invalid = 0
        print(f"📖 讀取：{file_path.name}")
        with file_path.open("r", encoding="utf-8-sig") as source:
            for line_number, line in enumerate(source, start=1):
                if not line.strip():
                    continue
                try:
                    data = json.loads(line)
                    chunk = normalize_jsonl_chunk(data)
                except (json.JSONDecodeError, TypeError, ValueError) as exc:
                    print(f"  ❌ 第 {line_number} 行無法解析：{exc}")
                    chunk = None

                if chunk is None:
                    totals["invalid_rows"] += 1
                    file_invalid += 1
                    continue
                if chunk["chunk_id"] in seen_chunk_ids:
                    totals["duplicate_chunk_ids"] += 1
                    continue

                seen_chunk_ids.add(chunk["chunk_id"])
                pending.append(chunk)
                totals["valid_rows"] += 1
                file_valid += 1
                if len(pending) >= batch_size:
                    _insert_batch(pending, totals, insert_fn)

        print(f"  ✅ 有效 {file_valid} 筆；無效 {file_invalid} 筆")

    _insert_batch(pending, totals, insert_fn)
    if dry_run:
        print("🧪 Dry-run：JSONL 已驗證，未寫入 Milvus，也未重建 BM25。")
    else:
        print("⚙️ 正在依目前可檢索資料重建 BM25 Index...")
        totals["bm25_count"] = build_bm25_fn()

    print("\n🎉 批次匯入完成")
    print(f"檔案數：{totals['files']}")
    print(f"有效資料：{totals['valid_rows']}")
    print(f"JSONL 內重複 Chunk ID：{totals['duplicate_chunk_ids']}")
    print(f"新增 Milvus：{totals['inserted']}")
    print(f"Milvus 既有重複：{totals['skipped_duplicate']}")
    print(f"BM25 筆數：{totals['bm25_count']}")
    return totals


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="批次匯入已切割的醫療 JSONL")
    parser.add_argument("--folder", default=str(Path(__file__).resolve().parents[1] / "data/knowledge"), help="JSONL 資料夾")
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    parser.add_argument(
        "--rebuild-collection",
        action="store_true",
        help="刪除並重建 Milvus collection；不會刪除 defense_memory.db",
    )
    parser.add_argument("--dry-run", action="store_true", help="只驗證 JSONL，不寫入資料庫")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    try:
        batch_import_jsonl(
            args.folder,
            batch_size=args.batch_size,
            rebuild_collection=args.rebuild_collection,
            dry_run=args.dry_run,
        )
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        raise SystemExit(f"❌ 匯入中止：{exc}") from exc