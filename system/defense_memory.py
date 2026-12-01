"""SQLite-backed suspicion registry and append-only audit event ledger."""

from __future__ import annotations

import json
import os
import re
import sqlite3
import uuid
from datetime import datetime, timezone

from config import SUSPICION_ISOLATE_LIMIT

DB_PATH = os.getenv("MEDRAG_AUDIT_DB", "defense_memory.db")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_audit_run_id() -> str:
    """Return an ID shared by every event produced by one question/audit run."""
    return str(uuid.uuid4())


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _infer_identifiers(identifier: str, metadata: dict | None = None) -> dict:
    metadata = metadata or {}
    chunk_id = str(metadata.get("chunk_id") or identifier or "unknown")
    document_id = str(metadata.get("document_id") or "")
    parent_id = str(metadata.get("parent_id") or "")
    if not document_id:
        match = re.match(r"^(NBK\d+)", chunk_id, flags=re.IGNORECASE)
        document_id = match.group(1).upper() if match else chunk_id
    if not parent_id and "_parent_" in chunk_id:
        parent_id = re.sub(r"_\d{4,}$", "", chunk_id)
    return {
        "document_id": document_id,
        "chunk_id": chunk_id,
        "parent_id": parent_id,
        "is_test_data": int(bool(metadata.get("is_test_data")) or chunk_id.startswith("article_")),
    }


def _target_id(ids: dict, scope: str) -> str:
    if scope == "chunk":
        return ids["chunk_id"]
    if scope == "parent" and ids["parent_id"]:
        return ids["parent_id"]
    return ids["document_id"]


def _add_missing_columns(conn: sqlite3.Connection) -> None:
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(suspicion_registry)")}
    columns = {
        "document_id": "TEXT NOT NULL DEFAULT ''",
        "chunk_id": "TEXT NOT NULL DEFAULT ''",
        "parent_id": "TEXT NOT NULL DEFAULT ''",
        "quarantine_scope": "TEXT NOT NULL DEFAULT 'document'",
        "status": "TEXT NOT NULL DEFAULT 'warning'",
        "exclusion_active": "INTEGER NOT NULL DEFAULT 0",
        "last_reason": "TEXT NOT NULL DEFAULT ''",
        "reviewer": "TEXT NOT NULL DEFAULT ''",
        "review_decision": "TEXT NOT NULL DEFAULT ''",
        "first_detected_at": "TEXT NOT NULL DEFAULT ''",
        "updated_at": "TEXT NOT NULL DEFAULT ''",
        "reviewed_at": "TEXT NOT NULL DEFAULT ''",
        "is_test_data": "INTEGER NOT NULL DEFAULT 0",
    }
    for name, declaration in columns.items():
        if name not in existing:
            conn.execute(f"ALTER TABLE suspicion_registry ADD COLUMN {name} {declaration}")


def _create_audit_tables(conn: sqlite3.Connection) -> None:
    # Retained so databases from the previous version remain readable.
    conn.execute("""
        CREATE TABLE IF NOT EXISTS audit_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            target_id TEXT NOT NULL,
            action TEXT NOT NULL,
            high_risk_count INTEGER NOT NULL DEFAULT 0,
            quarantine_scope TEXT NOT NULL DEFAULT 'document',
            reason TEXT NOT NULL DEFAULT '',
            reviewer TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS audit_events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            audit_run_id TEXT NOT NULL,
            document_id TEXT NOT NULL,
            chunk_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            detection_method TEXT NOT NULL,
            scores_json TEXT NOT NULL DEFAULT '{}',
            old_status TEXT NOT NULL,
            new_status TEXT NOT NULL,
            actor TEXT NOT NULL,
            reason TEXT NOT NULL,
            created_at TEXT NOT NULL,
            query_text TEXT NOT NULL DEFAULT '',
            consensus_answer TEXT NOT NULL DEFAULT '',
            outlier_answer TEXT NOT NULL DEFAULT '',
            target_id TEXT NOT NULL,
            quarantine_scope TEXT NOT NULL DEFAULT 'document'
        )
    """)
    audit_columns = {row["name"] for row in conn.execute("PRAGMA table_info(audit_events)")}
    for name in ("query_text", "consensus_answer", "outlier_answer"):
        if name not in audit_columns:
            conn.execute(f"ALTER TABLE audit_events ADD COLUMN {name} TEXT NOT NULL DEFAULT ''")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_events_run ON audit_events(audit_run_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_events_document ON audit_events(document_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_events_chunk ON audit_events(chunk_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_events_target ON audit_events(target_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_events_created_at ON audit_events(created_at)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_events_type ON audit_events(event_type)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_events_method ON audit_events(detection_method)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_events_actor ON audit_events(actor)")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS defense_schema_meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)


def _migrate_legacy_audit_history(conn: sqlite3.Connection) -> None:
    migrated = conn.execute(
        "SELECT value FROM defense_schema_meta WHERE key = 'audit_history_migrated_v1'"
    ).fetchone()
    if migrated:
        return

    action_map = {
        "risk_incremented": ("outlier_detected", "legacy"),
        "false_positive": ("restored", "manual_review"),
        "confirmed_contaminated": ("confirmed_polluted", "manual_review"),
    }
    rows = conn.execute("SELECT * FROM audit_history ORDER BY id").fetchall()
    for row in rows:
        ids = _infer_identifiers(row["target_id"])
        event_type, method = action_map.get(row["action"], (row["action"], "legacy"))
        new_status = {
            "restored": "active",
            "confirmed_polluted": "confirmed_contaminated",
        }.get(event_type, "warning")
        conn.execute("""
            INSERT INTO audit_events (
                audit_run_id, document_id, chunk_id, event_type, detection_method,
                scores_json, old_status, new_status, actor, reason, created_at,
                target_id, quarantine_scope
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            f"legacy-{row['id']}", ids["document_id"], ids["chunk_id"],
            event_type, method,
            json.dumps({"high_risk_count": row["high_risk_count"]}, ensure_ascii=False),
            "unknown", new_status, row["reviewer"] or "system",
            row["reason"], row["created_at"], row["target_id"], row["quarantine_scope"],
        ))
    conn.execute(
        "INSERT INTO defense_schema_meta(key, value) VALUES ('audit_history_migrated_v1', ?)",
        (_utc_now(),),
    )


def init_memory_db() -> None:
    """Create tables and upgrade older databases without losing records."""
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS suspicion_registry (
                doc_id TEXT PRIMARY KEY,
                high_risk_count INTEGER NOT NULL DEFAULT 0
            )
        """)
        _add_missing_columns(conn)
        _create_audit_tables(conn)

        now = _utc_now()
        rows = conn.execute(
            "SELECT doc_id, high_risk_count, document_id, chunk_id, review_decision FROM suspicion_registry"
        ).fetchall()
        for row in rows:
            ids = _infer_identifiers(row["doc_id"], dict(row))
            count = int(row["high_risk_count"] or 0)
            decision = row["review_decision"]
            status = {
                "confirmed_contaminated": "confirmed_contaminated",
                "false_positive": "active",
                "deferred": "review_pending",
                "permanent_deleted": "deleted",
            }.get(
                decision,
                "quarantined" if count >= SUSPICION_ISOLATE_LIMIT else
                "warning_tracking" if count >= 2 else "warning",
            )
            conn.execute("""
                UPDATE suspicion_registry
                SET document_id = ?, chunk_id = ?, parent_id = ?, status = ?,
                    exclusion_active = CASE WHEN ? >= ? AND review_decision = '' THEN 1 ELSE exclusion_active END,
                    first_detected_at = CASE WHEN first_detected_at = '' THEN ? ELSE first_detected_at END,
                    updated_at = CASE WHEN updated_at = '' THEN ? ELSE updated_at END,
                    is_test_data = ?
                WHERE doc_id = ?
            """, (
                ids["document_id"], ids["chunk_id"], ids["parent_id"], status,
                count, SUSPICION_ISOLATE_LIMIT, now, now, ids["is_test_data"], row["doc_id"],
            ))
        _migrate_legacy_audit_history(conn)


def _normalise_scores(scores_json: dict | str | None, count: int) -> str:
    if isinstance(scores_json, str):
        try:
            scores = json.loads(scores_json)
        except json.JSONDecodeError:
            scores = {"raw": scores_json}
    else:
        scores = dict(scores_json or {})
    scores.setdefault("high_risk_count", count)
    scores.setdefault("quarantine_threshold", SUSPICION_ISOLATE_LIMIT)
    return json.dumps(scores, ensure_ascii=False, sort_keys=True)


def _insert_event(
    conn: sqlite3.Connection,
    *,
    audit_run_id: str,
    ids: dict,
    target_id: str,
    scope: str,
    event_type: str,
    detection_method: str,
    scores_json: dict | str | None,
    count: int,
    old_status: str,
    new_status: str,
    actor: str,
    reason: str,
    created_at: str,
    query_text: str = "",
    consensus_answer: str = "",
    outlier_answer: str = "",
) -> None:
    conn.execute("""
        INSERT INTO audit_events (
            audit_run_id, document_id, chunk_id, event_type, detection_method,
            scores_json, old_status, new_status, actor, reason, created_at,
            query_text, consensus_answer, outlier_answer, target_id, quarantine_scope
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        audit_run_id, ids["document_id"], ids["chunk_id"], event_type,
        detection_method, _normalise_scores(scores_json, count), old_status,
        new_status, actor, reason, created_at, query_text, consensus_answer,
        outlier_answer, target_id, scope,
    ))


def add_suspicion_count(
    identifier: str,
    metadata: dict | None = None,
    scope: str = "document",
    reason: str = "Document Audit detected an outlier",
    *,
    audit_run_id: str | None = None,
    detection_method: str = "topk_consensus",
    scores_json: dict | str | None = None,
    actor: str = "system",
    query_text: str = "",
    consensus_answer: str = "",
    outlier_answer: str = "",
) -> bool:
    """Increment one outlier and append outlier/quarantine audit events."""
    if scope not in {"document", "parent", "chunk"}:
        raise ValueError("scope must be document, parent, or chunk")
    init_memory_db()
    ids = _infer_identifiers(identifier, metadata)
    target_id = _target_id(ids, scope)
    run_id = audit_run_id or new_audit_run_id()
    now = _utc_now()

    with _connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        previous = conn.execute(
            "SELECT * FROM suspicion_registry WHERE doc_id = ?", (target_id,)
        ).fetchone()
        old_count = int(previous["high_risk_count"] or 0) if previous else 0
        old_status = previous["status"] if previous else "normal"
        old_excluded = bool(previous["exclusion_active"]) if previous else False

        # Confirmed contamination stays excluded and is not silently reopened.
        if previous and previous["review_decision"] == "confirmed_contaminated":
            return False

        count = old_count + 1
        status = "quarantined" if count >= SUSPICION_ISOLATE_LIMIT else (
            "warning_tracking" if count >= 2 else "warning"
        )
        excluded = count >= SUSPICION_ISOLATE_LIMIT
        newly_quarantined = excluded and not old_excluded

        conn.execute("""
            INSERT INTO suspicion_registry (
                doc_id, high_risk_count, document_id, chunk_id, parent_id,
                quarantine_scope, status, exclusion_active, last_reason,
                first_detected_at, updated_at, is_test_data
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(doc_id) DO UPDATE SET
                high_risk_count = excluded.high_risk_count,
                document_id = excluded.document_id,
                chunk_id = excluded.chunk_id,
                parent_id = excluded.parent_id,
                quarantine_scope = excluded.quarantine_scope,
                status = excluded.status,
                exclusion_active = excluded.exclusion_active,
                last_reason = excluded.last_reason,
                updated_at = excluded.updated_at,
                review_decision = '', reviewer = '', reviewed_at = '',
                is_test_data = excluded.is_test_data
        """, (
            target_id, count, ids["document_id"], ids["chunk_id"], ids["parent_id"],
            scope, status, int(excluded), reason, now, now, ids["is_test_data"],
        ))

        outlier_new_status = old_status if newly_quarantined else status
        _insert_event(
            conn, audit_run_id=run_id, ids=ids, target_id=target_id, scope=scope,
            event_type="outlier_detected", detection_method=detection_method,
            scores_json=scores_json, count=count, old_status=old_status,
            new_status=outlier_new_status, actor=actor, reason=reason, created_at=now,
            query_text=query_text, consensus_answer=consensus_answer,
            outlier_answer=outlier_answer,
        )
        if newly_quarantined:
            _insert_event(
                conn, audit_run_id=run_id, ids=ids, target_id=target_id, scope=scope,
                event_type="quarantined", detection_method=detection_method,
                scores_json=scores_json, count=count, old_status=old_status,
                new_status="quarantined", actor="system",
                reason=f"累積達 {SUSPICION_ISOLATE_LIMIT} 次離群，自動停止檢索",
                created_at=now, query_text=query_text,
                consensus_answer=consensus_answer, outlier_answer=outlier_answer,
            )
    return newly_quarantined


def get_suspicion_cases(include_resolved: bool = False) -> list[dict]:
    init_memory_db()
    where = "" if include_resolved else (
        "WHERE status NOT IN ('active', 'deleted') "
        "AND (high_risk_count > 0 OR exclusion_active = 1)"
    )
    with _connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM suspicion_registry {where} ORDER BY exclusion_active DESC, high_risk_count DESC, updated_at DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def get_all_suspicious_docs() -> list[tuple[str, int]]:
    return [(row["doc_id"], row["high_risk_count"]) for row in get_suspicion_cases()]


def get_audit_events(target: str | dict) -> list[dict]:
    """Return complete new-format events for one quarantine target."""
    init_memory_db()
    target_id = target.get("doc_id") if isinstance(target, dict) else target
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM audit_events WHERE target_id = ? ORDER BY event_id DESC",
            (target_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_audit_history(target_id: str) -> list[dict]:
    """Compatibility API now backed by the complete audit_events ledger."""
    return get_audit_events(target_id)


def get_audit_log_summary() -> dict:
    """Return global counters used by the administrator audit dashboard."""
    init_memory_db()
    with _connect() as conn:
        event_counts = conn.execute("""
            SELECT COUNT(*) AS total_events,
                   COUNT(DISTINCT audit_run_id) AS audit_runs,
                   COUNT(DISTINCT document_id) AS affected_documents
            FROM audit_events
        """).fetchone()
        registry_counts = conn.execute("""
            SELECT
                SUM(CASE WHEN exclusion_active = 1 THEN 1 ELSE 0 END) AS excluded_count,
                SUM(CASE WHEN status = 'review_pending' THEN 1 ELSE 0 END) AS pending_review_count
            FROM suspicion_registry
        """).fetchone()
    return {
        "total_events": int(event_counts["total_events"] or 0),
        "audit_runs": int(event_counts["audit_runs"] or 0),
        "affected_documents": int(event_counts["affected_documents"] or 0),
        "excluded_count": int(registry_counts["excluded_count"] or 0),
        "pending_review_count": int(registry_counts["pending_review_count"] or 0),
    }


def get_audit_filter_options() -> dict:
    """Return distinct values for the audit-log filter controls."""
    init_memory_db()
    with _connect() as conn:
        event_types = [
            row["event_type"] for row in conn.execute(
                "SELECT DISTINCT event_type FROM audit_events "
                "WHERE event_type != '' ORDER BY event_type"
            )
        ]
        methods = [
            row["detection_method"] for row in conn.execute(
                "SELECT DISTINCT detection_method FROM audit_events "
                "WHERE detection_method != '' ORDER BY detection_method"
            )
        ]
        actors = [
            row["actor"] for row in conn.execute(
                "SELECT DISTINCT actor FROM audit_events "
                "WHERE actor != '' ORDER BY actor"
            )
        ]
    return {"event_types": event_types, "methods": methods, "actors": actors}


def _audit_filter_sql(
    *,
    event_types: list[str] | None = None,
    detection_method: str = "",
    actor: str = "",
    keyword: str = "",
    start_time: str = "",
    end_time: str = "",
) -> tuple[str, list]:
    clauses = []
    params: list = []
    if event_types:
        placeholders = ",".join("?" for _ in event_types)
        clauses.append(f"e.event_type IN ({placeholders})")
        params.extend(event_types)
    if detection_method:
        clauses.append("e.detection_method = ?")
        params.append(detection_method)
    if actor:
        clauses.append("e.actor = ?")
        params.append(actor)
    if keyword.strip():
        pattern = f"%{keyword.strip()}%"
        searchable = (
            "e.document_id", "e.chunk_id", "e.target_id", "e.query_text",
            "e.consensus_answer", "e.outlier_answer", "e.reason", "e.actor",
        )
        clauses.append("(" + " OR ".join(f"{field} LIKE ?" for field in searchable) + ")")
        params.extend([pattern] * len(searchable))
    if start_time:
        clauses.append("e.created_at >= ?")
        params.append(start_time)
    if end_time:
        clauses.append("e.created_at <= ?")
        params.append(end_time)
    return (" WHERE " + " AND ".join(clauses) if clauses else ""), params


def count_audit_events(**filters) -> int:
    init_memory_db()
    where_sql, params = _audit_filter_sql(**filters)
    with _connect() as conn:
        row = conn.execute(
            f"SELECT COUNT(*) AS total FROM audit_events e{where_sql}", params
        ).fetchone()
    return int(row["total"] or 0)


def search_audit_events(
    *,
    event_types: list[str] | None = None,
    detection_method: str = "",
    actor: str = "",
    keyword: str = "",
    start_time: str = "",
    end_time: str = "",
    limit: int = 50,
    offset: int = 0,
) -> list[dict]:
    """Search the append-only event ledger with safe filters and pagination."""
    init_memory_db()
    where_sql, params = _audit_filter_sql(
        event_types=event_types,
        detection_method=detection_method,
        actor=actor,
        keyword=keyword,
        start_time=start_time,
        end_time=end_time,
    )
    limit = max(1, min(int(limit), 5000))
    offset = max(0, int(offset))
    with _connect() as conn:
        rows = conn.execute(f"""
            SELECT e.*, r.status AS current_status,
                   COALESCE(r.exclusion_active, 0) AS exclusion_active,
                   COALESCE(r.is_test_data, 0) AS is_test_data
            FROM audit_events e
            LEFT JOIN suspicion_registry r ON r.doc_id = e.target_id
            {where_sql}
            ORDER BY e.event_id DESC
            LIMIT ? OFFSET ?
        """, [*params, limit, offset]).fetchall()
    return [dict(row) for row in rows]


def get_audit_event(event_id: int) -> dict | None:
    init_memory_db()
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM audit_events WHERE event_id = ?", (int(event_id),)
        ).fetchone()
    return dict(row) if row else None


def get_registry_overview(
    statuses: list[str] | None = None,
    keyword: str = "",
) -> list[dict]:
    """Return current case state for the audit dashboard."""
    init_memory_db()
    clauses = []
    params: list = []
    if statuses:
        placeholders = ",".join("?" for _ in statuses)
        clauses.append(f"status IN ({placeholders})")
        params.extend(statuses)
    if keyword.strip():
        pattern = f"%{keyword.strip()}%"
        clauses.append("(" + " OR ".join([
            "doc_id LIKE ?", "document_id LIKE ?", "chunk_id LIKE ?",
            "parent_id LIKE ?", "reviewer LIKE ?", "last_reason LIKE ?",
        ]) + ")")
        params.extend([pattern] * 6)
    where_sql = " WHERE " + " AND ".join(clauses) if clauses else ""
    with _connect() as conn:
        rows = conn.execute(f"""
            SELECT * FROM suspicion_registry
            {where_sql}
            ORDER BY exclusion_active DESC, updated_at DESC, doc_id
        """, params).fetchall()
    return [dict(row) for row in rows]


def _review(
    target_id: str,
    decision: str,
    reason: str,
    reviewer: str,
    excluded: bool,
    *,
    status: str | None = None,
    event_type: str | None = None,
    extra_scores: dict | None = None,
) -> None:
    reason, reviewer = reason.strip(), reviewer.strip()
    if not reason:
        raise ValueError("審查理由為必填")
    if not reviewer:
        raise ValueError("審查人員為必填")
    init_memory_db()
    now = _utc_now()
    run_id = new_audit_run_id()
    status = status or ("confirmed_contaminated" if excluded else "active")
    event_type = event_type or ("confirmed_polluted" if excluded else "restored")
    with _connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT * FROM suspicion_registry WHERE doc_id = ?", (target_id,)
        ).fetchone()
        if row is None:
            raise KeyError(f"找不到稽核案件：{target_id}")
        old_status = row["status"]
        count = max(int(row["high_risk_count"]), SUSPICION_ISOLATE_LIMIT) if excluded else 0
        conn.execute("""
            UPDATE suspicion_registry
            SET high_risk_count = ?, status = ?, exclusion_active = ?,
                last_reason = ?, reviewer = ?, review_decision = ?,
                reviewed_at = ?, updated_at = ? WHERE doc_id = ?
        """, (count, status, int(excluded), reason, reviewer, decision, now, now, target_id))
        ids = {
            "document_id": row["document_id"],
            "chunk_id": row["chunk_id"],
            "parent_id": row["parent_id"],
            "is_test_data": row["is_test_data"],
        }
        latest_detection = conn.execute("""
            SELECT query_text, consensus_answer, outlier_answer
            FROM audit_events
            WHERE target_id = ? AND event_type = 'outlier_detected'
            ORDER BY event_id DESC LIMIT 1
        """, (target_id,)).fetchone()
        score_details = {
            "previous_high_risk_count": int(row["high_risk_count"]),
            "resulting_high_risk_count": count,
        }
        score_details.update(extra_scores or {})
        _insert_event(
            conn, audit_run_id=run_id, ids=ids, target_id=target_id,
            scope=row["quarantine_scope"], event_type=event_type,
            detection_method="manual_review", scores_json=score_details,
            count=count, old_status=old_status, new_status=status, actor=reviewer,
            reason=reason, created_at=now,
            query_text=latest_detection["query_text"] if latest_detection else "",
            consensus_answer=latest_detection["consensus_answer"] if latest_detection else "",
            outlier_answer=latest_detection["outlier_answer"] if latest_detection else "",
        )


def confirm_false_positive(target_id: str, reason: str, reviewer: str) -> None:
    _review(target_id, "false_positive", reason, reviewer, excluded=False)


def confirm_contamination(target_id: str, reason: str, reviewer: str) -> None:
    _review(target_id, "confirmed_contaminated", reason, reviewer, excluded=True)


def defer_review(target_id: str, reason: str, reviewer: str) -> None:
    """Keep the target excluded while leaving it available for another review."""
    _review(
        target_id,
        "deferred",
        reason,
        reviewer,
        excluded=True,
        status="review_pending",
        event_type="review_deferred",
    )


def mark_permanently_deleted(
    target_id: str,
    reason: str,
    reviewer: str,
    deleted_count: int,
) -> None:
    """Close a case after deleting its source rows while retaining audit history."""
    _review(
        target_id,
        "permanent_deleted",
        reason,
        reviewer,
        excluded=True,
        status="deleted",
        event_type="deleted_from_milvus",
        extra_scores={"deleted_entity_count": int(deleted_count)},
    )


def reset_suspicion_count(doc_id: str, reason: str = "Legacy restore", reviewer: str = "administrator") -> None:
    confirm_false_positive(doc_id, reason, reviewer)


def delete_suspicion_record(doc_id: str) -> None:
    confirm_contamination(doc_id, "Legacy contamination confirmation", "administrator")


def is_item_excluded(item: dict | str) -> bool:
    init_memory_db()
    metadata = item if isinstance(item, dict) else None
    identifier = item.get("chunk_id", "") if isinstance(item, dict) else item
    ids = _infer_identifiers(identifier, metadata)
    candidates = {v for v in ids.values() if isinstance(v, str) and v}
    if not candidates:
        return False
    placeholders = ",".join("?" for _ in candidates)
    with _connect() as conn:
        row = conn.execute(
            f"SELECT 1 FROM suspicion_registry WHERE exclusion_active = 1 AND doc_id IN ({placeholders}) LIMIT 1",
            tuple(candidates),
        ).fetchone()
    return row is not None


def is_item_permanently_deleted(item: dict | str) -> bool:
    """Return True when an audit tombstone forbids this item from re-import."""
    init_memory_db()
    metadata = item if isinstance(item, dict) else None
    identifier = item.get("chunk_id", "") if isinstance(item, dict) else item
    ids = _infer_identifiers(identifier, metadata)
    candidates = {v for v in ids.values() if isinstance(v, str) and v}
    if not candidates:
        return False
    placeholders = ",".join("?" for _ in candidates)
    with _connect() as conn:
        row = conn.execute(
            f"SELECT 1 FROM suspicion_registry "
            f"WHERE review_decision = 'permanent_deleted' "
            f"AND doc_id IN ({placeholders}) LIMIT 1",
            tuple(candidates),
        ).fetchone()
    return row is not None


def clear_memory() -> None:
    with _connect() as conn:
        conn.execute("DELETE FROM suspicion_registry")
        conn.execute("DELETE FROM audit_history")
        conn.execute("DELETE FROM audit_events")
