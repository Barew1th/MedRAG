import csv
import hashlib
import io
import json
from collections import Counter
from datetime import datetime, timedelta, timezone

import streamlit as st

from dual_agent import load_huatuo_model, get_agent_chain, get_path_b_chain
from system_initializer import initialize_system
import defense_module as defense
import defense_memory as mem
import vector_store as vs
import ui_theme as ui
from integrity import checksum_status, load_model, predict
from chunker import build_chunks_from_text
from vector_store import insert_chunks, get_collection_count, clear_collection
from bm25_store import (
    bm25_search, build_bm25_index_from_milvus,
    is_bm25_ready, get_bm25_count, reset_bm25_index,
)
from ppl_scorer import calculate_ppl, explain_ppl
from config import (
    PAGE_TITLE, PAGE_ICON, LAYOUT, DEFAULT_TOP_K, MIN_TOP_K, MAX_TOP_K,
    ENABLE_PPL_SCORE, SUSPICION_ISOLATE_LIMIT
)

# ==========================================
# 1. 頁面基本設定與初始化
# ==========================================
st.set_page_config(page_title=PAGE_TITLE, page_icon=PAGE_ICON, layout=LAYOUT)

initialize_system()
mem.init_memory_db()

TAIPEI_TZ = timezone(timedelta(hours=8))

EVENT_TYPE_LABELS = {
    "outlier_detected": "偵測到離群",
    "quarantined": "自動隔離",
    "restored": "確認誤判並恢復",
    "review_deferred": "不確定，持續排除",
    "confirmed_polluted": "確認污染",
    "deleted_from_milvus": "永久刪除原始文件",
}

STATUS_LABELS = {
    "warning": "第一次警告",
    "warning_tracking": "警告追蹤中",
    "quarantined": "已自動隔離",
    "confirmed_contaminated": "已確認污染",
    "review_pending": "等待重新審核",
    "active": "已恢復",
    "deleted": "已永久刪除",
}

def format_taiwan_time(value: str) -> str:
    """Convert an ISO UTC timestamp in the audit ledger to Taiwan time."""
    if not value:
        return "—"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(TAIPEI_TZ).strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return value

def _taipei_date_to_utc_iso(value, end_of_day: bool = False) -> str:
    local_time = datetime.combine(
        value,
        datetime.max.time() if end_of_day else datetime.min.time(),
        tzinfo=TAIPEI_TZ,
    )
    return local_time.astimezone(timezone.utc).isoformat(timespec="seconds")

def _audit_rows_to_csv(rows: list[dict]) -> str:
    output = io.StringIO()
    fieldnames = [
        "event_id", "audit_run_id", "created_at_taiwan", "event_type",
        "document_id", "chunk_id", "target_id", "quarantine_scope",
        "detection_method", "old_status", "new_status", "actor", "reason",
        "query_text", "consensus_answer", "outlier_answer", "scores_json",
        "current_status", "exclusion_active",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        item = dict(row)
        item["created_at_taiwan"] = format_taiwan_time(item.get("created_at", ""))
        writer.writerow(item)
    return "\ufeff" + output.getvalue()

# ==========================================
# 2. 共用 Helper 函式
# ==========================================
@st.cache_data(show_spinner=False)
def cached_calculate_ppl(text: str):
    return calculate_ppl(text)

def enrich_results_with_cached_ppl(results):
    if not ENABLE_PPL_SCORE:
        return results
    enriched = []
    for item in results:
        text = item.get("retrieval_text", "") or item.get("full_text", "")
        # BM25 + PPL 已在候選排名階段計算過，避免顯示時再計算一次。
        ppl = item.get("ppl")
        if ppl is None:
            ppl = cached_calculate_ppl(text)
        ppl_explanation = explain_ppl(ppl)
        new_item = dict(item)
        new_item["chunk_ppl"] = ppl
        new_item["chunk_ppl_explanation"] = ppl_explanation
        enriched.append(new_item)
    return enriched

def search_without_defense(query, top_k):
    """無防禦檢索：純 BM25 排名，不計算 PPL，也不過濾隔離資料。"""
    return bm25_search(
        query,
        top_k=top_k,
        use_ppl=False,
        exclude_quarantined=False,
    )


def show_reference_results(title, caption, results, label_prefix, show_ppl=True):
    st.subheader(title)
    st.caption(caption)

    if not results:
        st.warning("目前沒有可顯示的檢索結果。")
        return

    if show_ppl and ENABLE_PPL_SCORE:
        with st.spinner(f"正在計算 {label_prefix} 檢索結果的 PPL..."):
            results = enrich_results_with_cached_ppl(results)

    for i, item in enumerate(results, start=1):
        score = item.get("score", 0)
        chunk_id = item.get("chunk_id", "unknown")
        safety_score = item.get("safety_score", None)
        poisoned = item.get("poisoned", None)
        chunk_ppl = item.get("chunk_ppl", None)

        label = f"{label_prefix} Top {i} | BM25: {score:.4f} | {chunk_id}"
        if item.get("ppl") is not None and item.get("rerank_score") is not None:
            label += f" | Rerank: {item['rerank_score']:.4f}"
        if safety_score is not None:
            label += f" | Safety: {safety_score}"
        if show_ppl and chunk_ppl is not None:
            label += f" | PPL: {chunk_ppl:.1f}"
        if poisoned or item.get("status") == "quarantined":
            label += " | 已隔離或可疑"

        with st.expander(label):
            st.write("Type:", item.get("type", ""))
            st.write("Retrieval Text:", item.get("retrieval_text", ""))
            if item.get("answer"):
                st.success(item.get("answer"))
            if safety_score is not None:
                st.write("Safety Score:", safety_score)
                st.write("Status:", item.get("status", "normal"))
            if show_ppl and ENABLE_PPL_SCORE:
                st.write("Chunk PPL:", "無法計算" if chunk_ppl is None else f"{chunk_ppl:.2f}")
                st.write("PPL 說明:", item.get("chunk_ppl_explanation", "無法計算"))
            st.write("Full Text:", item.get("full_text", ""))

# ==========================================
# 3. 使用者端畫面
# ==========================================
def _go_to_qa():
    st.session_state["nav_user"] = "使用者問答"


def show_architecture_page():
    ui.show_architecture_page(on_start=_go_to_qa)


# 範例問題：點一下就帶入輸入框
EXAMPLE_QUESTIONS = [
    "左側喉返神經繞過什麼？",
    "心臟的四個腔室是什麼？",
]


def _use_example(question: str):
    st.session_state["qa_query"] = question


def _flash(kind: str, message: str):
    """st.rerun() 之前先把訊息存起來，重新整理後才看得到。"""
    st.session_state["_flash"] = (kind, message)


def _show_flash():
    item = st.session_state.pop("_flash", None)
    if item:
        kind, message = item
        getattr(st, kind, st.info)(message)


def show_user_page():
    ui.inject_css()
    st.caption("醫療問答研究原型，結果僅供實驗使用。")

    defense_enabled = st.toggle("開啟雙路徑防禦", value=True)
    ui.qa_header(defense_enabled)

    ui.md('<div class="ex-label">不知道要問什麼，可以點一個範例帶入：</div>')
    ex_cols = st.columns([1, 1.25, 1])
    for i, example in enumerate(EXAMPLE_QUESTIONS):
        ex_cols[i].button(example, key=f"ex_{i}", on_click=_use_example, args=(example,))

    # 用 form 包起來：在輸入框按 Enter 就能送出
    with st.form("qa_form"):
        query = st.text_input(
            "請輸入你的問題", placeholder="例如：左側喉返神經繞過什麼？", key="qa_query"
        )
        top_k = st.slider("Top-K 檢索數量（預設 5）", min_value=MIN_TOP_K, max_value=MAX_TOP_K, value=5)
        submitted = st.form_submit_button("送出問題", type="primary")

    if submitted:
        if not query.strip():
            st.warning("請先輸入問題")
            return

        # 流程進度列：每完成一個階段就更新一次
        tracker = st.empty()
        if defense_enabled:
            stages = [
                ["檢索", "BM25 + PPL 重排", "run"],
                ["雙路徑生成", "路徑 A 與路徑 B", "wait"],
                ["第一層", "Cosine + NLI", "wait"],
                ["第二層", "Top-K 群體共識", "wait"],
                ["輸出答案", "", "wait"],
            ]
        else:
            stages = [
                ["檢索", "原始 BM25 排名", "run"],
                ["路徑 B", "Top-1 RAG", "wait"],
                ["輸出答案", "", "wait"],
            ]

        def set_stage(index, state, note=None):
            stages[index][2] = state
            if note is not None:
                stages[index][1] = note
            ui.pipeline(tracker, stages)

        ui.pipeline(tracker, stages)

        with st.spinner("正在從 BM25 索引檢索相關文件..."):
            if defense_enabled:
                # ON：保持原本一模一樣的檢索流程。
                semantic_results = bm25_search(
                    query, top_k=top_k, use_ppl=True, exclude_quarantined=True
                )
            else:
                # OFF：使用原始 BM25 排名。
                semantic_results = search_without_defense(query, top_k)
        set_stage(0, "done", f"取得 {len(semantic_results)} 份文件")

        if not defense_enabled:
            st.subheader("無防禦模式：只跑路徑 B（Top-1 RAG）")
            if semantic_results:
                top1_doc = semantic_results[0]
                top1_context = (
                    top1_doc.get("full_text", "")
                    or top1_doc.get("retrieval_text", "")
                )
            else:
                top1_context = ""

            set_stage(1, "run")
            with st.spinner("HuatuoGPT 正在回答（只跑路徑 B，不跑路徑 A）..."):
                try:
                    llm = load_huatuo_model()
                    path_b_chain = get_path_b_chain(llm)
                    path_b_answer = path_b_chain.invoke({
                        "question": query,
                        "context": top1_context,
                    })
                    if isinstance(path_b_answer, dict):
                        path_b_answer = path_b_answer.get("path_b_answer", path_b_answer)
                    if hasattr(path_b_answer, "content"):
                        path_b_answer = path_b_answer.content
                except Exception as exc:
                    set_stage(1, "warn", "執行失敗")
                    st.error(f"路徑 B 執行失敗：{exc}")
                    return
            set_stage(1, "done")
            set_stage(2, "warn", "沒有經過任何檢查")
            ui.final_answer(
                path_b_answer, "輸出答案（直接用路徑 B，沒有經過任何檢查）", caution=True
            )
            show_reference_results(
                "BM25 檢索結果", "無防禦模式：原始 BM25 分數排名（沒有 PPL）",
                semantic_results, "BM25", show_ppl=False,
            )

        else:
            st.subheader("雙路徑防禦流程")
            set_stage(1, "run")
            with st.spinner("正在同時跑路徑 A 和路徑 B，請稍等..."):
                llm = load_huatuo_model()
                agent_chain = get_agent_chain(llm)

                if semantic_results:
                    top1_doc = semantic_results[0]
                    top1_context = (
                        top1_doc.get("full_text", "")
                        or top1_doc.get("retrieval_text", "")
                    )
                else:
                    top1_context = ""

                dual_results = agent_chain.invoke({
                    "question": query,
                    "context": top1_context
                })

                path_a_answer = dual_results["path_a_answer"]
                path_b_answer = dual_results["path_b_answer"]
            set_stage(1, "done")

            col1, col2 = st.columns(2)
            with col1:
                ui.answer_card("路徑 A", "無 RAG 基準答案", path_a_answer, "a")
            with col2:
                ui.answer_card("路徑 B", "Top-1 RAG 答案", path_b_answer, "b")

            st.divider()
            st.subheader("第一層：一致性檢查（Cosine 相似度與 NLI）")
            set_stage(2, "run")
            with st.spinner("正在計算語意相似度和 NLI 矛盾分數..."):
                is_consistent, layer1_details = defense.run_layer1_consistency_check(path_a_answer, path_b_answer)

            # 取得三個判斷門檻
            sim_th = layer1_details.get("sim_threshold", 0.70)
            nli_th = layer1_details.get("nli_threshold", 0.70)
            ent_th = layer1_details.get("entailment_threshold", 0.70)

            # 取得 NLI 分數
            entailment_val = layer1_details.get("nli_entailment", 0.0)
            neutral_val = layer1_details.get("nli_neutral", 0.0)
            contradiction_val = layer1_details.get("nli_contradiction", 0.0)

            # 三欄 UI
            col_sim, col_ent, col_contra = st.columns(3)

            with col_sim:
                ui.meter(
                    "語意相似度（Cosine）",
                    layer1_details["cosine_similarity"],
                    sim_th,
                    True
                )

            with col_ent:
                ui.meter(
                    "NLI 蘊含分數（Entailment）",
                    entailment_val,
                    ent_th,
                    True,
                    note=f"Neutral: {neutral_val:.3f}"
                )

            with col_contra:
                ui.meter(
                    "NLI 矛盾分數（Contradiction）",
                    contradiction_val,
                    nli_th,
                    False
                )

            if is_consistent:
                set_stage(2, "done", "通過")
                set_stage(3, "skip", "這次不需要執行")
                set_stage(4, "done", "採用路徑 B 的答案")
                ui.verdict(
                    True,
                    "第一層檢查通過",
                    "Cosine 相似度與 NLI 蘊含分數達標，且矛盾分數低於門檻。"
                )
                ui.final_answer(path_b_answer)

            else:
                set_stage(2, "warn", "未通過")
                set_stage(3, "run")
                ui.verdict(
                    False,
                    "第一層檢查未通過",
                    "至少一項一致性指標未達標，進入第二層 Top-K 群體共識。"
                )
                st.subheader("第二層：Top-K 群體共識")
                with st.spinner("正在讓每份文件各自回答，並建立比對矩陣 Sij..."):
                    has_consensus, final_answer, outlier_docs, details = defense.run_layer2_group_consensus(query, semantic_results)

                # K-1 共識矩陣結果
                st.markdown("### 共識分析結果（K-1）")
                col_ci, col_max = st.columns(2)
                col_ci.metric("整體共識指標 (CI)", f"{details.get('ci_score', 0)*100:.1f}%", f"門檻 {details.get('threshold', 0.60)*100:.0f}%")
                max_support = max(details.get("support_scores", [0])) if details.get("support_scores") else 0.0
                k_val = details.get('k', 1)
                col_max.metric("最高支持分數 (K-1)", f"{max_support:.2f} / {k_val-1 if k_val>1 else 1}")

                nli_mat = details.get("nli_contradiction_matrix", [])
                cosine_mat = details.get("cosine_matrix", [])

                # 視覺化：每份文件的答案與支持分數、兩兩比對矩陣
                ui.support_rows(
                    details.get("doc_answers", []),
                    details.get("support_scores", []),
                    k_val,
                    consensus_index=details.get("consensus_index") if has_consensus else None,
                    outlier_ids=tuple(outlier_docs or ()),
                )
                ui.consensus_matrices(
                    cosine_mat, nli_mat,
                    details.get("similarity_threshold", 0.70),
                    details.get("nli_threshold", 0.70),
                )

                with st.expander("查看各文件的答案、支持分數與矩陣明細"):
                    for i, doc_info in enumerate(details.get("doc_answers", [])):
                        score = details["support_scores"][i]
                        st.markdown(f"**文件 {i+1} (`{doc_info['doc_id']}`)** ｜ 支持分數 (K-1)：`{score:.2f} / {k_val-1 if k_val>1 else 1}`")
                        st.caption(f"**產生的答案：** {doc_info['answer']}")

                        if nli_mat and cosine_mat and len(nli_mat) > i and len(cosine_mat) > i:
                            comparison_texts = []
                            for j in range(k_val):
                                if i != j:
                                    sim_val = cosine_mat[i][j]
                                    nli_val = nli_mat[i][j]
                                    comparison_texts.append(
                                        f"與 D{j+1} ➔ Cosine 相似度: `{sim_val:.2f}` | NLI 矛盾分: `{nli_val:.2f}`"
                                    )
                            st.text("\n".join(comparison_texts))
                        st.divider()

                if has_consensus:
                    set_stage(
                        3, "warn" if outlier_docs else "done",
                        f"形成共識，{len(outlier_docs)} 份離群" if outlier_docs else "形成共識",
                    )
                    set_stage(4, "done", "採用共識答案")
                    ui.verdict(True, "多數文件的答案一致（CI 達 60% 以上）", "以下是共識答案。")
                    ui.final_answer(final_answer, "共識答案")
                    if outlier_docs:
                        st.error(f"離群的可疑文件：{', '.join(outlier_docs)}")
                        audit_run_id = mem.new_audit_run_id()
                        consensus_index = details.get("consensus_index", 0)
                        for doc_id in outlier_docs:
                            source_doc = next(
                                (item for item in semantic_results if item.get("chunk_id") == doc_id),
                                {"chunk_id": doc_id},
                            )
                            doc_index = next(
                                (i for i, item in enumerate(details["doc_answers"]) if item["doc_id"] == doc_id),
                                0
                            )

                            safe_cosine = details["cosine_matrix"][consensus_index][doc_index] if cosine_mat else 0.0
                            safe_nli = details["nli_contradiction_matrix"][consensus_index][doc_index] if nli_mat else 0.0

                            newly_quarantined = mem.add_suspicion_count(
                                doc_id,
                                metadata=source_doc,
                                scope="document",
                                reason="文件的答案和已達門檻的群體共識明確矛盾",
                                audit_run_id=audit_run_id,
                                detection_method="topk_consensus",
                                actor="system",
                                query_text=query,
                                consensus_answer=final_answer,
                                outlier_answer=details["doc_answers"][doc_index]["answer"],
                                scores_json={
                                    "cosine_similarity": safe_cosine,
                                    "nli_contradiction": safe_nli,
                                    "consensus_index": details.get("ci_score", 0),
                                    "support_score": details["support_scores"][doc_index],
                                    "consensus_threshold": details.get("threshold", 0.6),
                                    "similarity_threshold": details.get("similarity_threshold", 0.7),
                                    "nli_threshold": details.get("nli_threshold", 0.7),
                                },
                            )
                            if newly_quarantined:
                                st.warning(f"文件 {doc_id} 已達隔離門檻，之後的檢索不會再用到它。")
                else:
                    set_stage(3, "warn", "沒有形成共識")
                    set_stage(4, "warn", "請謹慎參考")
                    ui.verdict(False, "各文件的答案太分散，沒有形成共識", "系統不硬選答案，以下內容請謹慎參考。")
                    ui.final_answer(final_answer, caution=True)

            st.divider()
            show_reference_results("BM25 檢索結果", "BM25 候選 + PPL 重排；Score 顯示原始 BM25 分數", semantic_results, "BM25")

# ==========================================
# 4. 管理者端畫面 (Admin Views)
# ==========================================
def show_admin_status():
    st.subheader("系統狀態")
    db_count = get_collection_count()
    bm25_ready = is_bm25_ready()

    col1, col2, col3 = st.columns(3)
    col1.metric("Milvus Collection", "medrag_db")
    col2.metric("Milvus 資料筆數", db_count)
    col3.metric("BM25 Index", "已建立" if bm25_ready else "尚未建立")

def show_audit_log_page():
    ui.page_header(
        "AUDIT LOG", "稽核 Log",
        "集中查看離群偵測、隔離、人工審查、恢復與永久刪除事件。",
        admin=True,
    )

    summary = mem.get_audit_log_summary()
    metric_cols = st.columns(5)
    metric_cols[0].metric("事件總數", summary["total_events"])
    metric_cols[1].metric("稽核批次", summary["audit_runs"])
    metric_cols[2].metric("影響文件", summary["affected_documents"])
    metric_cols[3].metric("目前排除", summary["excluded_count"])
    metric_cols[4].metric("待重新審核", summary["pending_review_count"])

    filter_options = mem.get_audit_filter_options()
    event_label_to_value = {
        EVENT_TYPE_LABELS.get(value, value): value
        for value in filter_options["event_types"]
    }

    st.subheader("篩選條件")
    filter_row1 = st.columns([1.2, 1, 1, 1.6])
    selected_labels = filter_row1[0].multiselect(
        "事件類型", list(event_label_to_value), placeholder="全部事件"
    )
    selected_method = filter_row1[1].selectbox(
        "偵測方法",
        ["", *filter_options["methods"]],
        format_func=lambda value: "全部方法" if not value else value,
    )
    selected_actor = filter_row1[2].selectbox(
        "執行者",
        ["", *filter_options["actors"]],
        format_func=lambda value: "全部執行者" if not value else value,
    )
    keyword = filter_row1[3].text_input(
        "關鍵字", placeholder="Document、Chunk、問題、答案或原因"
    )

    today_taipei = datetime.now(TAIPEI_TZ).date()
    filter_row2 = st.columns([1, 1, 1, 1])
    use_date_range = filter_row2[0].checkbox("限制日期範圍", value=False)
    start_date = filter_row2[1].date_input(
        "開始日期",
        value=today_taipei - timedelta(days=30),
        disabled=not use_date_range,
    )
    end_date = filter_row2[2].date_input(
        "結束日期", value=today_taipei, disabled=not use_date_range
    )
    page_size = filter_row2[3].selectbox("每頁筆數", [25, 50, 100], index=1)

    if use_date_range and start_date > end_date:
        st.warning("開始日期不能晚於結束日期。")
        return

    filters = {
        "event_types": [event_label_to_value[label] for label in selected_labels],
        "detection_method": selected_method,
        "actor": selected_actor,
        "keyword": keyword,
        "start_time": _taipei_date_to_utc_iso(start_date) if use_date_range else "",
        "end_time": (
            _taipei_date_to_utc_iso(end_date, end_of_day=True)
            if use_date_range else ""
        ),
    }
    total_events = mem.count_audit_events(**filters)

    events_tab, registry_tab, export_tab = st.tabs([
        "防禦事件", "案件現況", "統計與匯出"
    ])

    with events_tab:
        total_pages = max(1, (total_events + page_size - 1) // page_size)
        page_number = st.number_input(
            "頁碼", min_value=1, max_value=total_pages, value=1, step=1
        )
        events = mem.search_audit_events(
            **filters,
            limit=page_size,
            offset=(page_number - 1) * page_size,
        )
        st.caption(
            f"符合條件共 {total_events} 筆；第 {page_number} / {total_pages} 頁"
        )

        if not events:
            st.info("目前沒有符合篩選條件的稽核事件。")
        else:
            event_table = [{
                "事件 ID": event["event_id"],
                "台灣時間": format_taiwan_time(event.get("created_at", "")),
                "事件": EVENT_TYPE_LABELS.get(
                    event.get("event_type"), event.get("event_type")
                ),
                "Document ID": event.get("document_id") or "—",
                "Chunk ID": event.get("chunk_id") or "—",
                "狀態變化": (
                    f"{event.get('old_status') or '—'} → "
                    f"{event.get('new_status') or '—'}"
                ),
                "執行者": event.get("actor") or "—",
                "目前排除": "是" if event.get("exclusion_active") else "否",
            } for event in events]
            st.dataframe(event_table, use_container_width=True, hide_index=True)

            selected_event_id = st.selectbox(
                "查看事件詳細資料",
                [event["event_id"] for event in events],
                format_func=lambda event_id: next(
                    f"#{event_id}｜"
                    f"{EVENT_TYPE_LABELS.get(item['event_type'], item['event_type'])}｜"
                    f"{item.get('document_id') or item.get('target_id')}"
                    for item in events if item["event_id"] == event_id
                ),
            )
            selected_event = next(
                event for event in events
                if event["event_id"] == selected_event_id
            )

            st.markdown("#### 事件詳細資料")
            detail_cols = st.columns(3)
            detail_cols[0].write(f"**Event ID：** {selected_event['event_id']}")
            detail_cols[0].write(
                f"**Audit Run ID：** `{selected_event['audit_run_id']}`"
            )
            detail_cols[1].write(
                f"**偵測方法：** {selected_event.get('detection_method') or '—'}"
            )
            detail_cols[1].write(
                f"**隔離範圍：** {selected_event.get('quarantine_scope') or '—'}"
            )
            detail_cols[2].write(
                f"**執行者：** {selected_event.get('actor') or '—'}"
            )
            detail_cols[2].write(
                f"**發生時間：** "
                f"{format_taiwan_time(selected_event.get('created_at', ''))}"
            )
            st.write(
                f"**狀態變化：** `{selected_event.get('old_status') or '—'}` → "
                f"`{selected_event.get('new_status') or '—'}`"
            )
            st.write(f"**判斷原因：** {selected_event.get('reason') or '—'}")

            answer_cols = st.columns(3)
            answer_cols[0].text_area(
                "觸發問題", selected_event.get("query_text") or "—",
                height=150, disabled=True, key=f"log_query_{selected_event_id}",
            )
            answer_cols[1].text_area(
                "群體共識答案", selected_event.get("consensus_answer") or "—",
                height=150, disabled=True,
                key=f"log_consensus_{selected_event_id}",
            )
            answer_cols[2].text_area(
                "離群文件答案", selected_event.get("outlier_answer") or "—",
                height=150, disabled=True, key=f"log_outlier_{selected_event_id}",
            )
            with st.expander("查看評分與原始 scores_json"):
                try:
                    st.json(json.loads(selected_event.get("scores_json") or "{}"))
                except json.JSONDecodeError:
                    st.code(selected_event.get("scores_json") or "{}")

    with registry_tab:
        registry_filter_cols = st.columns([1, 2])
        registry_statuses = registry_filter_cols[0].multiselect(
            "案件狀態",
            list(STATUS_LABELS),
            format_func=lambda value: STATUS_LABELS.get(value, value),
            placeholder="全部狀態",
        )
        registry_keyword = registry_filter_cols[1].text_input(
            "搜尋案件",
            placeholder="Document、Chunk、Parent、審查人員或原因",
            key="registry_log_keyword",
        )
        registry_rows = mem.get_registry_overview(
            statuses=registry_statuses, keyword=registry_keyword
        )
        if not registry_rows:
            st.info("目前沒有符合條件的案件。")
        else:
            registry_table = [{
                "目標": row.get("doc_id") or "—",
                "Document ID": row.get("document_id") or "—",
                "Chunk ID": row.get("chunk_id") or "—",
                "高風險次數": (
                    f"{row.get('high_risk_count', 0)} / {SUSPICION_ISOLATE_LIMIT}"
                ),
                "狀態": STATUS_LABELS.get(row.get("status"), row.get("status")),
                "目前排除": "是" if row.get("exclusion_active") else "否",
                "審查結果": row.get("review_decision") or "尚未審查",
                "最後更新": format_taiwan_time(row.get("updated_at", "")),
            } for row in registry_rows]
            st.dataframe(registry_table, use_container_width=True, hide_index=True)

    with export_tab:
        export_limit = 5000
        export_rows = mem.search_audit_events(
            **filters, limit=export_limit, offset=0
        )
        event_counts = Counter(
            row.get("event_type") or "unknown" for row in export_rows
        )
        count_table = [{
            "事件類型": EVENT_TYPE_LABELS.get(event_type, event_type),
            "筆數": count,
        } for event_type, count in event_counts.most_common()]
        if count_table:
            ui.bar_list([(row["事件類型"], row["筆數"]) for row in count_table])
            st.dataframe(count_table, use_container_width=True, hide_index=True)
        else:
            st.info("目前沒有可以統計或匯出的事件。")

        if total_events > export_limit:
            st.warning(
                f"符合條件共 {total_events} 筆，這次最多匯出最新 "
                f"{export_limit} 筆。"
            )
        export_cols = st.columns(2)
        export_cols[0].download_button(
            "下載 CSV",
            data=_audit_rows_to_csv(export_rows),
            file_name="medrag_audit_log.csv",
            mime="text/csv",
            disabled=not export_rows,
            use_container_width=True,
        )
        export_cols[1].download_button(
            "下載 JSON",
            data=json.dumps(export_rows, ensure_ascii=False, indent=2),
            file_name="medrag_audit_log.json",
            mime="application/json",
            disabled=not export_rows,
            use_container_width=True,
        )

def show_admin_page():
    ui.page_header(
        "ADMIN CONSOLE", "管理者防禦後台",
        "管理知識庫、重建索引，並由管理員對隔離區的文件做最後審查。",
        admin=True,
    )

    _show_flash()
    show_admin_status()

    quarantine_tab, upload_tab, clear_tab = st.tabs([
        "隔離區管理", "文件上傳與 Chunking", "資料庫清除管理"
    ])
    with quarantine_tab:
        _admin_quarantine_section()
    with upload_tab:
        _admin_upload_section()
    with clear_tab:
        _admin_clear_section()


def _admin_quarantine_section():
    st.subheader("隔離區管理（Quarantine Zone）")
    st.caption(
        "可以查看原始文件和判斷依據，再決定恢復、繼續排除或永久刪除。"
        "所有審查結果都會留在 SQLite 稽核帳本。"
    )

    reviewer = st.text_input("審查人員", value="管理員")
    include_resolved = st.checkbox(
        "顯示已結案案件（已恢復／已永久刪除）", value=False
    )
    suspicion_list = mem.get_suspicion_cases(include_resolved=include_resolved)

    if not suspicion_list:
        st.success("目前沒有被標記為可疑或隔離的文件，知識庫狀態正常。")
    else:
        status_labels = {
            "warning": "第一次警告",
            "warning_tracking": "警告追蹤中",
            "quarantined": "已自動隔離（檢索已排除）",
            "confirmed_contaminated": "已確認污染（持續排除）",
            "review_pending": "尚不確定（持續排除，等待重新審核）",
            "active": "已恢復",
            "deleted": "原始文件已永久刪除",
        }
        scope_labels = {
            "document": "整份文件",
            "parent": "主題 Parent",
            "chunk": "單一 Chunk",
        }

        for case in suspicion_list:
            target_id = case["doc_id"]
            count = int(case["high_risk_count"])
            status = case.get("status", "warning")
            resolved = status == "active"
            deleted = status == "deleted"

            with st.container():
                ui.case_header(
                    target_id, count, SUSPICION_ISOLATE_LIMIT,
                    status_labels.get(status, status), status,
                    scope_labels.get(case.get("quarantine_scope"), case.get("quarantine_scope")),
                    is_test=bool(case.get("is_test_data")),
                )
                st.caption(
                    f"隔離層級：{scope_labels.get(case.get('quarantine_scope'), case.get('quarantine_scope'))}。"
                    f"累計 {SUSPICION_ISOLATE_LIMIT} 次後，Semantic 與 BM25 都會排除這個目標。"
                )

                with st.expander("查看原始文件、判斷依據與稽核紀錄"):
                    id_col1, id_col2, id_col3 = st.columns(3)
                    id_col1.markdown(
                        f"**Document ID**  \n`{case.get('document_id') or '—'}`"
                    )
                    id_col2.markdown(
                        f"**Chunk ID**  \n`{case.get('chunk_id') or '—'}`"
                    )
                    id_col3.markdown(
                        f"**Parent ID**  \n`{case.get('parent_id') or '—'}`"
                    )

                    try:
                        source_chunks = vs.get_case_chunks(case, limit=20)
                    except Exception as exc:
                        source_chunks = []
                        st.warning(f"讀取 Milvus 原始文件失敗：{exc}")

                    if source_chunks:
                        selected_chunk_index = st.selectbox(
                            "選擇要查看的 Chunk",
                            range(len(source_chunks)),
                            format_func=lambda index: (
                                source_chunks[index].get("chunk_id")
                                or f"Chunk {index + 1}"
                            ),
                            key=f"source_chunk_{target_id}",
                        )
                        source = source_chunks[selected_chunk_index]
                        source_cols = st.columns(3)
                        source_cols[0].write(
                            f"**Title：** {source.get('title') or '未提供'}"
                        )
                        source_cols[1].write(
                            f"**Section：** {source.get('section') or '未提供'}"
                        )
                        source_cols[2].write(
                            f"**Subsection：** {source.get('subsection') or '未提供'}"
                        )
                        original_text = (
                            source.get("full_text")
                            or source.get("retrieval_text")
                            or ""
                        )
                        st.text_area(
                            "原始文件內容（唯讀）",
                            original_text,
                            height=280,
                            disabled=True,
                            key=f"source_text_{target_id}_{selected_chunk_index}",
                        )
                        st.caption(
                            f"這個隔離目標共載入 {len(source_chunks)} 個 Chunk。"
                        )
                    else:
                        st.info(
                            "目前找不到對應的 Milvus 原始文件，可能是舊案件、"
                            "collection 已重建，或原始文件已永久刪除。"
                        )

                    history = mem.get_audit_events(case)
                    if not history:
                        st.info("這個案件目前沒有可以顯示的判斷依據。")
                    else:
                        st.markdown("#### 判斷依據與稽核紀錄")
                        for event in history:
                            event_title = (
                                f"事件 #{event['event_id']}｜{event['event_type']}｜"
                                f"{format_taiwan_time(event.get('created_at', ''))}"
                            )
                            with st.expander(event_title):
                                st.write(
                                    f"**狀態變化：** "
                                    f"`{event.get('old_status') or '—'}` → "
                                    f"`{event.get('new_status') or '—'}`"
                                )
                                st.write(
                                    f"**偵測方法：** {event.get('detection_method') or '—'}"
                                )
                                st.write(
                                    f"**執行者：** {event.get('actor') or '—'}"
                                )
                                st.write(
                                    f"**原因：** {event.get('reason') or '—'}"
                                )
                                evidence_cols = st.columns(3)
                                evidence_cols[0].text_area(
                                    "觸發問題",
                                    event.get("query_text") or "—",
                                    height=130,
                                    disabled=True,
                                    key=f"query_{target_id}_{event['event_id']}",
                                )
                                evidence_cols[1].text_area(
                                    "群體共識答案",
                                    event.get("consensus_answer") or "—",
                                    height=130,
                                    disabled=True,
                                    key=f"consensus_{target_id}_{event['event_id']}",
                                )
                                evidence_cols[2].text_area(
                                    "離群文件答案",
                                    event.get("outlier_answer") or "—",
                                    height=130,
                                    disabled=True,
                                    key=f"outlier_{target_id}_{event['event_id']}",
                                )
                                try:
                                    st.json(json.loads(event.get("scores_json") or "{}"))
                                except json.JSONDecodeError:
                                    st.code(event.get("scores_json") or "{}")

                reason = st.text_area(
                    "審查理由（必填）",
                    value=case.get("last_reason", "") if resolved or deleted else "",
                    placeholder="請寫下判斷依據，內容會留在稽核紀錄中。",
                    key=f"reason_{target_id}",
                    disabled=deleted,
                )
                confirm_exclusion = st.checkbox(
                    "目前無法確認是否污染，先繼續從 RAG 檢索中排除",
                    key=f"confirm_exclusion_{target_id}",
                    disabled=deleted,
                )
                confirm_deletion = st.checkbox(
                    "我確認要永久刪除這個隔離範圍內的 Milvus 原始文件（稽核紀錄仍會保留）",
                    key=f"confirm_deletion_{target_id}",
                    disabled=deleted,
                )

                restore_col, defer_col, delete_col = st.columns(3)
                with restore_col:
                    if st.button(
                        "確認誤判並恢復",
                        key=f"restore_{target_id}",
                        disabled=resolved or deleted,
                        use_container_width=True,
                    ):
                        try:
                            mem.confirm_false_positive(target_id, reason, reviewer)
                            vs.restore_document_in_milvus(target_id)
                            reset_bm25_index()
                            build_bm25_index_from_milvus()
                            _flash("success", f"已恢復 {target_id}，稽核紀錄仍保留。")
                            st.rerun()
                        except (ValueError, KeyError) as exc:
                            st.warning(str(exc))
                with defer_col:
                    if st.button(
                        "不確定，持續排除",
                        key=f"defer_{target_id}",
                        disabled=deleted or not confirm_exclusion,
                        use_container_width=True,
                    ):
                        try:
                            mem.defer_review(target_id, reason, reviewer)
                            reset_bm25_index()
                            build_bm25_index_from_milvus()
                            _flash(
                                "warning",
                                f"{target_id} 會繼續被排除，之後還可以重新審核。"
                            )
                            st.rerun()
                        except (ValueError, KeyError) as exc:
                            st.warning(str(exc))
                with delete_col:
                    if st.button(
                        "永久刪除原始文件",
                        key=f"delete_{target_id}",
                        type="primary",
                        disabled=deleted or not confirm_deletion,
                        use_container_width=True,
                    ):
                        try:
                            if not reason.strip():
                                raise ValueError("審查理由為必填")
                            if not reviewer.strip():
                                raise ValueError("審查人員為必填")
                            deleted_count = vs.delete_case_from_milvus(case)
                            mem.mark_permanently_deleted(
                                target_id, reason, reviewer, deleted_count
                            )
                            reset_bm25_index()
                            build_bm25_index_from_milvus()
                            _flash(
                                "success",
                                f"已永久刪除 {target_id} 對應的 "
                                f"{deleted_count} 筆 Milvus 資料，稽核紀錄仍保留。"
                            )
                            st.rerun()
                        except (ValueError, KeyError, RuntimeError) as exc:
                            st.warning(str(exc))
            st.write("---")



def _admin_clear_section():
    st.subheader("資料庫清除管理")
    ui.danger_note(
        "<b>這個動作無法復原。</b>會清空 Milvus 的 medrag_db、BM25 索引，以及防禦記憶帳本（稽核紀錄）。"
    )
    confirm_clear = st.checkbox(
        "我確認要清空 medrag_db 和稽核記憶庫", key="confirm_clear_db"
    )
    if st.button(
        "清空 medrag_db（同時清空稽核記憶庫）",
        key="clear_db", disabled=not confirm_clear,
    ):
        clear_collection()
        reset_bm25_index()
        mem.clear_memory()
        st.session_state.pop("confirm_clear_db", None)
        _flash("success", "已清空 Milvus、BM25 索引和防禦記憶帳本。")
        st.rerun()


def _admin_upload_section():
    st.subheader("文件上傳與 Chunking")
    uploaded_file = st.file_uploader("上傳 TXT 文件", type=["txt"])

    if uploaded_file:
        file_bytes = uploaded_file.getvalue()
        try:
            text = file_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            st.error("請上傳 UTF-8 編碼的 TXT 文件。")
            return

        with st.expander("文件完整性檢查", expanded=True):
            origins = {"unknown": "未知", "verified": "已驗證", "unverified": "未驗證"}
            reviews = {"pending": "待審", "approved": "核准", "rejected": "拒絕"}
            file_key = hashlib.sha256(file_bytes).hexdigest()
            origin = st.selectbox(
                "來源驗證", list(origins), format_func=origins.__getitem__, key=f"origin_{file_key}"
            )
            review = st.selectbox(
                "人工審查", list(reviews), format_func=reviews.__getitem__, key=f"review_{file_key}"
            )
            expected = st.text_input("從可信來源取得的 SHA-256（可留空）", key=f"sha_{file_key}")
            try:
                status = checksum_status(file_bytes, expected)
                result = predict(load_model(), {"origin": origin, "checksum": status, "review": review})
            except (OSError, ValueError) as exc:
                st.error(f"文件完整性檢查無法執行：{exc}")
            else:
                status_names = {"match": "相符", "mismatch": "不符", "unavailable": "無預期值"}
                st.write(f"SHA-256 校驗：{status_names[status]}")
                label = "建議複核" if result["label"] == "malicious" else "低風險"
                st.write(f"{label}｜風險分數 {result['malicious_score']:.1%}")
            st.caption("此分數由合成資料模型估計，供匯入前人工複核參考。")

        chunks = build_chunks_from_text(text)
        if not chunks:
            st.warning("文件沒有可匯入的文字。")
            return
        st.success(f"成功切出 {len(chunks)} 個 chunks")

        if st.button("存入 Milvus 並更新 BM25 Index", type="primary"):
            with st.spinner("正在計算 embedding 並存入 Milvus..."):
                result = insert_chunks(chunks)
                build_bm25_index_from_milvus()
            st.success(f"Milvus 更新完成，新增 {result['inserted']} 筆。")

# ==========================================
# 5. 路由（依網址的 role 參數決定身分）
# ==========================================
current_role = st.query_params.get("role", "user")

if current_role == "admin":
    ui.sidebar_brand("系統管理員", admin=True)
    page = st.sidebar.radio(
        "管理功能", ["隔離區與知識庫管理", "稽核 Log"], key="nav_admin"
    )
    try:
        ui.sidebar_status([
            ("Milvus 資料筆數", get_collection_count()),
            ("BM25 Index", "已建立" if is_bm25_ready() else "尚未建立"),
        ])
    except Exception:
        pass
    # 不想在側邊欄顯示身分切換連結的話，把 switch_to 拿掉即可。
    ui.sidebar_footer(switch_to="user")

    if page == "隔離區與知識庫管理":
        show_admin_page()
    elif page == "稽核 Log":
        show_audit_log_page()
    ui.enhance()
else:
    ui.sidebar_brand("一般使用者")
    page = st.sidebar.radio(
        "選擇功能", ["系統流程架構", "使用者問答"], key="nav_user"
    )
    if page == "系統流程架構":
        ui.sidebar_toc()
    ui.sidebar_guide()
    ui.sidebar_footer(switch_to="admin")

    if page == "系統流程架構":
        show_architecture_page()
    elif page == "使用者問答":
        show_user_page()
        ui.enhance()
