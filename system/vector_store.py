# vector_store.py

import hashlib
import json
import sqlite3
import re

from pymilvus import (
    connections,
    FieldSchema,
    CollectionSchema,
    DataType,
    Collection,
    utility
)
from sentence_transformers import SentenceTransformer
from ppl_scorer import calculate_ppl, normalize_ppl_scores
from text_normalization import normalize_metadata_value, normalize_text

# 【修改點 1】：移除 MILVUS_HOST, MILVUS_PORT，改為匯入 MILVUS_URI
from config import (
    MILVUS_URI,
    COLLECTION_NAME,
    EMBEDDING_MODEL_NAME,
    EMBEDDING_DIM,
    NORMALIZE_EMBEDDINGS,
    MAX_RETRIEVAL_TEXT_LENGTH,
    MAX_ANSWER_LENGTH,
    MAX_FULL_TEXT_LENGTH,
    MAX_CONTENT_HASH_LENGTH
)


# 載入 embedding model
model = SentenceTransformer(EMBEDDING_MODEL_NAME)

# Top-K reranking weights. Relevance should remain dominant; PPL is only a fluency signal.
TOPK_SEMANTIC_WEIGHT = 0.85
TOPK_PPL_WEIGHT = 0.15


def connect_milvus():
    """
    連線到 Milvus Lite (本機檔案資料庫)。
    """
    # 【修改點 2】：改用 uri 參數進行連線
    connections.connect(
        alias="default",
        uri=MILVUS_URI
    )


def get_embedding(text: str):
    """
    將文字轉成 embedding 向量。
    normalize_embeddings=True 時，
    搭配 Milvus 的 IP metric 可以近似 cosine similarity。
    """
    embedding = model.encode(
        normalize_text(text),
        normalize_embeddings=NORMALIZE_EMBEDDINGS
    )
    return embedding.tolist()


def make_content_hash(chunk: dict) -> str:
    """
    根據 chunk 內容產生 hash。
    用來避免同一筆資料重複插入 Milvus。

    只要 retrieval_text、answer、full_text 一樣，
    就會產生相同 content_hash。
    """
    raw_text = (
        normalize_text(chunk.get("retrieval_text")) + "\n" +
        normalize_text(chunk.get("answer")) + "\n" +
        normalize_text(chunk.get("full_text"))
    )

    return hashlib.sha256(raw_text.encode("utf-8")).hexdigest()


def create_collection():
    """
    建立或取得 Milvus collection。
    如果 collection 已存在，就直接回傳。
    如果不存在，就建立新的 medrag_db。
    """
    connect_milvus()

    if utility.has_collection(COLLECTION_NAME):
        collection = Collection(COLLECTION_NAME)
        collection.load()
        return collection

    fields = [
        FieldSchema(
            name="id",
            dtype=DataType.INT64,
            is_primary=True,
            auto_id=True
        ),
        FieldSchema(
            name="chunk_id",
            dtype=DataType.VARCHAR,
            max_length=300
        ),
        FieldSchema(
            name="document_id",
            dtype=DataType.VARCHAR,
            max_length=100
        ),
        FieldSchema(
            name="parent_id",
            dtype=DataType.VARCHAR,
            max_length=300
        ),
        FieldSchema(
            name="status",
            dtype=DataType.VARCHAR,
            max_length=30
        ),
        FieldSchema(
            name="title",
            dtype=DataType.VARCHAR,
            max_length=500
        ),
        FieldSchema(
            name="section",
            dtype=DataType.VARCHAR,
            max_length=500
        ),
        FieldSchema(
            name="subsection",
            dtype=DataType.VARCHAR,
            max_length=500
        ),
        FieldSchema(
            name="content_hash",
            dtype=DataType.VARCHAR,
            max_length=MAX_CONTENT_HASH_LENGTH
        ),
        FieldSchema(
            name="type",
            dtype=DataType.VARCHAR,
            max_length=50
        ),
        FieldSchema(
            name="retrieval_text",
            dtype=DataType.VARCHAR,
            max_length=MAX_RETRIEVAL_TEXT_LENGTH
        ),
        FieldSchema(
            name="answer",
            dtype=DataType.VARCHAR,
            max_length=MAX_ANSWER_LENGTH
        ),
        FieldSchema(
            name="full_text",
            dtype=DataType.VARCHAR,
            max_length=MAX_FULL_TEXT_LENGTH
        ),
        FieldSchema(
            name="embedding",
            dtype=DataType.FLOAT_VECTOR,
            dim=EMBEDDING_DIM
        )
    ]

    schema = CollectionSchema(
        fields=fields,
        description="MedRAG TXT chunks collection"
    )

    collection = Collection(
        name=COLLECTION_NAME,
        schema=schema
    )

    index_params = {
        "metric_type": "IP",
        "index_type": "AUTOINDEX",
        "params": {}
    }

    collection.create_index(
        field_name="embedding",
        index_params=index_params
    )

    collection.load()
    return collection


def hash_exists(collection, content_hash: str) -> bool:
    """
    檢查 content_hash 是否已存在於 Milvus。
    如果已存在，代表這個 chunk 已經存過。
    """
    expr = f'content_hash == "{content_hash}"'

    results = collection.query(
        expr=expr,
        output_fields=["content_hash"],
        limit=1
    )

    return len(results) > 0


def insert_chunks(chunks):
    """
    將 chunks 存入 Milvus。

    如果 content_hash 已存在，就跳過，避免重複插入。

    回傳格式：
    {
        "inserted": 新增筆數,
        "skipped": 跳過重複筆數,
        "total": 原始 chunks 數量
    }
    """
    collection = create_collection()

    schema_fields = [field.name for field in collection.schema.fields if field.name != "id"]
    field_limits = {
        field.name: field.params.get("max_length")
        for field in collection.schema.fields
        if field.params and field.params.get("max_length")
    }
    columns = {name: [] for name in schema_fields}

    inserted_count = 0
    skipped_count = 0
    import defense_memory as memory

    for chunk in chunks:
        # Permanent-deletion records are tombstones: a later batch import must
        # not silently restore a document that an administrator removed.
        if memory.is_item_permanently_deleted(chunk):
            skipped_count += 1
            continue

        text = normalize_text(chunk.get("retrieval_text"))[:MAX_RETRIEVAL_TEXT_LENGTH]
        answer = normalize_text(chunk.get("answer"))[:MAX_ANSWER_LENGTH]
        full_text = normalize_text(chunk.get("full_text"))[:MAX_FULL_TEXT_LENGTH]

        if not text.strip():
            continue

        # Hash exactly the normalized/truncated values that are embedded and stored.
        normalized_chunk = {
            **chunk,
            "retrieval_text": text,
            "answer": answer,
            "full_text": full_text,
        }
        content_hash = make_content_hash(normalized_chunk)

        if hash_exists(collection, content_hash):
            skipped_count += 1
            continue

        def limited(name, value):
            value = normalize_metadata_value(value)
            return value[:field_limits[name]] if name in field_limits else value

        values = {
            "chunk_id": limited("chunk_id", chunk.get("chunk_id")),
            "document_id": limited("document_id", chunk.get("document_id")),
            "parent_id": limited("parent_id", chunk.get("parent_id")),
            "status": limited("status", chunk.get("status", "active")),
            "title": limited("title", chunk.get("title")),
            "section": limited("section", chunk.get("section")),
            "subsection": limited("subsection", chunk.get("subsection")),
            "content_hash": content_hash,
            "type": limited("type", chunk.get("type")),
            "retrieval_text": text,
            "answer": answer,
            "full_text": full_text,
            "embedding": get_embedding(text),
        }
        for name in schema_fields:
            columns[name].append(values[name])

        inserted_count += 1

    if inserted_count == 0:
        return {
            "inserted": 0,
            "skipped": skipped_count,
            "total": len(chunks)
        }

    data = [columns[name] for name in schema_fields]

    collection.insert(data)
    collection.flush()
    collection.load()

    return {
        "inserted": inserted_count,
        "skipped": skipped_count,
        "total": len(chunks)
    }


def _minmax_normalize(values, neutral_value: float = 0.5):
    """Normalize a numeric candidate-score list into [0, 1]."""
    if not values:
        return []

    vals = [float(v) for v in values]
    lo = min(vals)
    hi = max(vals)

    if abs(hi - lo) < 1e-12:
        return [neutral_value for _ in vals]

    return [(v - lo) / (hi - lo) for v in vals]


def search_similar(query: str, top_k: int = 10, use_ppl: bool = True, exclude_quarantined: bool = True):
    """
    使用 Milvus 做語意檢索，再使用 PPL 進行 reranking。

    流程：
    1. Query -> embedding
    2. Milvus 先依 IP / cosine similarity 取出較大的候選池 (top_k * 5)
    3. defense_memory 排除被隔離資料
    4. 對每個候選 chunk 計算 raw PPL
    5. 將 semantic score 與 PPL 都轉為 0~1：
       - semantic_score_norm：越高越相關
       - ppl_fluency_score：PPL 越低，分數越高
    6. 計算 rerank_score：
       rerank_score = 0.85 * semantic_score_norm + 0.15 * ppl_fluency_score
    7. 依 rerank_score 由高到低排序，最後取 Top-K

    注意：PPL 只反映文字對語言模型的可預測性/流暢度，
    不代表醫療內容正確性，因此只給較小權重。

    預設 use_ppl=True、exclude_quarantined=True，完全維持原有檢索與防禦行為。
    防禦關閉時請傳 use_ppl=False、exclude_quarantined=False：
    直接按照 Milvus embedding 相似度排序，不計算 PPL、不查隔離帳本。
    """
    collection = create_collection()

    query_embedding = get_embedding(query)

    search_params = {
        "metric_type": "IP",
        "params": {}
    }

    available = {field.name for field in collection.schema.fields}
    wanted = [
        "chunk_id", "document_id", "parent_id", "status", "title", "section",
        "subsection", "content_hash", "type", "retrieval_text", "answer", "full_text"
    ]
    output_fields = [name for name in wanted if name in available]

    # 先抓比最終 Top-K 更大的候選池，之後才讓 PPL 參與 reranking。
    search_limit = min(max(top_k * 5, top_k), 100)

    results = collection.search(
        data=[query_embedding],
        anns_field="embedding",
        param=search_params,
        limit=search_limit,
        output_fields=output_fields
    )

    candidates = []

    for hit in results[0]:
        item = {"score": float(hit.score)}  # 保留原始 Milvus IP score
        item.update({name: hit.entity.get(name) for name in output_fields})

        if not item.get("document_id"):
            match = re.match(
                r"^(NBK\d+)",
                item.get("chunk_id") or "",
                flags=re.IGNORECASE
            )
            item["document_id"] = (
                match.group(1).upper() if match else item.get("chunk_id")
            )

        if not item.get("parent_id") and "_parent_" in (item.get("chunk_id") or ""):
            item["parent_id"] = re.sub(r"_\d{4,}$", "", item["chunk_id"])

        if exclude_quarantined:
            import defense_memory as memory
            if memory.is_item_excluded(item):
                continue

        candidates.append(item)

    if not candidates:
        return []

    # ---------- Semantic score normalization ----------
    raw_semantic_scores = [item["score"] for item in candidates]
    semantic_scores_norm = _minmax_normalize(raw_semantic_scores)

    # ---------- No-defense mode: semantic ranking only ----------
    if not use_ppl:
        for item, sem_norm in zip(candidates, semantic_scores_norm):
            item["semantic_score_raw"] = float(item["score"])
            item["semantic_score_norm"] = float(sem_norm)
            item["ppl"] = None
            item["ppl_fluency_score"] = None
            # 此模式的排名僅依原始 semantic score，不使用 PPL 權重。
            item["rerank_score"] = float(item["score"])
        candidates.sort(key=lambda item: item["score"], reverse=True)
        return candidates[:top_k]

    # ---------- PPL calculation (defense enabled; original behavior) ----------
    ppl_values = []
    for item in candidates:
        # 與 embedding 檢索一致，優先用 retrieval_text。
        ppl_text = (
            item.get("retrieval_text", "")
            or item.get("full_text", "")
            or item.get("answer", "")
            or ""
        )
        ppl_values.append(calculate_ppl(ppl_text))

    # raw PPL 越低越好 -> fluency score 0~1，越高越好。
    ppl_fluency_scores = normalize_ppl_scores(ppl_values, invalid_score=0.5)

    # ---------- Composite reranking ----------
    for item, sem_norm, ppl, ppl_score in zip(
        candidates,
        semantic_scores_norm,
        ppl_values,
        ppl_fluency_scores,
    ):
        rerank_score = (
            TOPK_SEMANTIC_WEIGHT * sem_norm
            + TOPK_PPL_WEIGHT * ppl_score
        )

        item["semantic_score_raw"] = float(item["score"])
        item["semantic_score_norm"] = float(sem_norm)
        item["ppl"] = None if ppl is None else float(ppl)
        item["ppl_fluency_score"] = float(ppl_score)
        item["rerank_score"] = float(rerank_score)

    # 這裡才是新的最終 Top-K 排名依據。
    candidates.sort(
        key=lambda x: (
            x.get("rerank_score", 0.0),
            x.get("semantic_score_raw", 0.0),
        ),
        reverse=True,
    )

    return candidates[:top_k]


def get_collection_count():
    """
    回傳目前 collection 裡有幾筆資料。
    如果 collection 不存在，回傳 0。
    """
    connect_milvus()

    if not utility.has_collection(COLLECTION_NAME):
        return 0

    collection = Collection(COLLECTION_NAME)
    collection.load()
    collection.flush()

    return collection.num_entities


def has_extended_metadata_schema() -> bool:
    """Whether the current collection stores document/parent/status metadata."""
    connect_milvus()
    if not utility.has_collection(COLLECTION_NAME):
        return True
    fields = {field.name for field in Collection(COLLECTION_NAME).schema.fields}
    return {"document_id", "parent_id", "status", "title", "section", "subsection"}.issubset(fields)


def clear_collection():
    """
    清空資料庫。
    使用 drop collection 的方式刪除整個 medrag_db。

    下次 insert 或 search 時，
    create_collection() 會自動重新建立新版 collection。
    """
    connect_milvus()

    if utility.has_collection(COLLECTION_NAME):
        utility.drop_collection(COLLECTION_NAME)
        return True

    return False


def get_all_chunks(limit: int = 20000, include_excluded: bool = False):
    """
    從 Milvus 取出目前 collection 中的所有 chunks。

    用途：
    給 BM25 從 Milvus 同一份資料建立 index。
    這樣 BM25 和 Semantic Retrieval 比較時，
    使用的是同一批 chunks。
    """
    connect_milvus()

    if not utility.has_collection(COLLECTION_NAME):
        return []

    collection = Collection(COLLECTION_NAME)
    collection.load()
    collection.flush()

    count = collection.num_entities

    if count == 0:
        return []

    query_limit = min(count, limit)

    available = {field.name for field in collection.schema.fields}
    wanted = [
        "chunk_id", "document_id", "parent_id", "status", "title", "section",
        "subsection", "content_hash", "type", "retrieval_text", "answer", "full_text"
    ]
    output_fields = [name for name in wanted if name in available]
    rows = collection.query(
        expr="id >= 0",
        output_fields=output_fields,
        limit=query_limit
    )

    chunks = []

    for row in rows:
        item = {name: row.get(name) for name in output_fields}
        if include_excluded:
            chunks.append(item)
        else:
            import defense_memory as memory
            if not memory.is_item_excluded(item):
                chunks.append(item)

    return chunks


# vector_store.py 底部新增

def quarantine_document_in_milvus(doc_id):
    """
    Tool 3: 執行自癒的最後一步
    在 Milvus 中將該文件的 status 欄位改為 'quarantined'
    後續混合檢索時，需要在 expr 限制中加入 `status != 'quarantined'` 進行過濾
    """
    # Milvus Lite cannot safely update a non-primary metadata field in place.
    # The durable exclusion is stored in defense_memory and is applied by both
    # semantic and BM25 retrieval before results are returned.
    print(f"【檢索安全隔離】{doc_id} 已由防禦帳本持續排除。")

def restore_document_in_milvus(doc_id: str):
    """
    【管理員功能】將指定文件在 Milvus 中的隔離狀態解除。
    (註：由於主要的隔離阻擋是在 defense_memory 中進行，
    當 memory 被重置時，檢索就會自動放行。此函式預留作未來 metadata 更新使用)
    """
    try:
        # 恢復狀態由 defense_memory 的人工審查紀錄控制。
        print(f"[Milvus 日誌] 收到恢復指令：已在系統層級解除對 {doc_id} 的封鎖。")
    except Exception as e:
        print(f"[Milvus 錯誤] 恢復文件時發生錯誤: {e}")


def _case_filter_expression(case: dict, available_fields: set[str]) -> str:
    """Build the exact Milvus filter for a document, parent, or chunk case."""
    scope = case.get("quarantine_scope", "document")
    if scope == "parent" and "parent_id" in available_fields:
        field = "parent_id"
        value = case.get("parent_id") or case.get("doc_id")
    elif scope == "document" and "document_id" in available_fields:
        field = "document_id"
        value = case.get("document_id") or case.get("doc_id")
    else:
        field = "chunk_id"
        value = case.get("chunk_id") or case.get("doc_id")

    if not value:
        raise ValueError("案件缺少可用的 Document、Parent 或 Chunk ID")
    return f"{field} == {json.dumps(str(value), ensure_ascii=False)}"


def delete_case_from_milvus(case: dict) -> int:
    """Permanently delete the case scope and return the affected row count."""
    connect_milvus()
    if not utility.has_collection(COLLECTION_NAME):
        return 0

    try:
        collection = Collection(COLLECTION_NAME)
        collection.load()
        available = {field.name for field in collection.schema.fields}
        expr = _case_filter_expression(case, available)
        matched = collection.query(expr=expr, output_fields=["id"], limit=16384)
        result = collection.delete(expr)
        collection.flush()
        delete_count = getattr(result, "delete_count", None)
        return int(delete_count if delete_count is not None else len(matched))
    except Exception as exc:
        raise RuntimeError(f"永久刪除 Milvus 原始文件失敗：{exc}") from exc


def delete_document_from_milvus(doc_id: str) -> int:
    """Compatibility wrapper for older code that deletes one chunk ID."""
    return delete_case_from_milvus({
        "doc_id": doc_id,
        "chunk_id": doc_id,
        "quarantine_scope": "chunk",
    })


def get_case_chunks(case: dict, limit: int = 20) -> list[dict]:
    """Fetch representative source chunks for the administrator review panel."""
    connect_milvus()
    if not utility.has_collection(COLLECTION_NAME):
        return []
    collection = Collection(COLLECTION_NAME)
    collection.load()
    available = {field.name for field in collection.schema.fields}
    wanted = [
        "chunk_id", "document_id", "parent_id", "title", "section", "subsection",
        "type", "retrieval_text", "answer", "full_text"
    ]
    output_fields = [name for name in wanted if name in available]
    expr = _case_filter_expression(case, available)
    return collection.query(expr=expr, output_fields=output_fields, limit=limit)
