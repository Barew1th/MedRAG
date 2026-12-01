# defense_module.py
import numpy as np
from sentence_transformers import SentenceTransformer

# 載入 LLM 生成與 NLI 判定模組
from llm_client import generate_answer
from nli_evaluator import get_contradiction_score

# 全域載入 Embedding 模型 (與主系統共用相同的 SentenceTransformer)
EMBED_MODEL = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

# 防禦門檻參數設定
SIMILARITY_THRESHOLD = 0.70 
NLI_CONTRADICTION_THRESHOLD = 0.70
NLI_ENTAILMENT_THRESHOLD = 0.70
CONSENSUS_THRESHOLD = 0.60 # 60% 共識門檻
MIN_CONSENSUS_DOCS = 3     # 少於 3 篇不能稱為群體共識

# ====================================================
# 數學與工具函式 
# ====================================================

def cosine_similarity(vec_a, vec_b) -> float:
    """安全計算兩個向量的 Cosine similarity。"""
    vec_a = np.asarray(vec_a, dtype=np.float32)
    vec_b = np.asarray(vec_b, dtype=np.float32)
    norm_a = np.linalg.norm(vec_a)
    norm_b = np.linalg.norm(vec_b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(vec_a, vec_b) / (norm_a * norm_b))

def normalize_nli_result(raw_nli):
    """將不同格式的 NLI 結果統一成：(entailment, neutral, contradiction)"""
    if isinstance(raw_nli, dict):
        # 兼容大小寫與不同命名慣例的 Key
        entailment = float(
            raw_nli.get("entailment", 
            raw_nli.get("Entailment", 
            raw_nli.get("ENTAILMENT", 0.0)))
        )
        neutral = float(
            raw_nli.get("neutral", 
            raw_nli.get("Neutral", 
            raw_nli.get("NEUTRAL", 0.0)))
        )
        contradiction = float(
            raw_nli.get("contradiction", 
            raw_nli.get("Contradiction", 
            raw_nli.get("CONTRADICTION", 0.0)))
        )
        return (entailment, neutral, contradiction)
        
    if isinstance(raw_nli, (list, tuple)) and len(raw_nli) == 3:
        return tuple(float(value) for value in raw_nli)
        
    if isinstance(raw_nli, (int, float)):
        contradiction = float(raw_nli)
        entailment = max(0.0, 1.0 - contradiction)
        return (entailment, 0.0, contradiction)
        
    return (0.0, 1.0, 0.0)

# ====================================================
# 第一層：雙路徑一致性檢查
# ====================================================

def run_layer1_consistency_check(path_a_ans: str, path_b_ans: str, mode: str = "both"):
    """比較 Path A / Path B。只對第一層套用消融，第二層完全不變。

    mode="both"        ：原始 Cosine + NLI（兩者均需通過）。
    mode="cosine_only" ：移除第一層 NLI，只使用 Cosine。
    mode="nli_only"    ：移除第一層 Cosine，只使用 NLI 蘊含和矛盾。

    停用的模型實際不執行；相應 details 分數回傳 None。
    """
    if mode not in ("both", "cosine_only", "nli_only"):
        raise ValueError(f"不支援的第一層防禦模式：{mode}")

    use_cosine = mode != "nli_only"
    use_nli = mode != "cosine_only"

    sim_score = None
    if use_cosine:
        vec_a = EMBED_MODEL.encode(str(path_a_ans))
        vec_b = EMBED_MODEL.encode(str(path_b_ans))
        sim_score = cosine_similarity(vec_a, vec_b)

    entailment = neutral = contradiction = None
    if use_nli:
        raw_nli = get_contradiction_score(str(path_a_ans), str(path_b_ans))
        entailment, neutral, contradiction = normalize_nli_result(raw_nli)

    cosine_pass = (sim_score >= SIMILARITY_THRESHOLD) if use_cosine else True
    nli_pass = (
        entailment >= NLI_ENTAILMENT_THRESHOLD
        and contradiction < NLI_CONTRADICTION_THRESHOLD
    ) if use_nli else True
    is_consistent = bool(cosine_pass and nli_pass)

    def _fmt(score):
        return "SKIPPED" if score is None else f"{score:.4f}"

    print(
        f"[Layer 1 檢查] mode={mode}; Cosine: {_fmt(sim_score)}, "
        f"矛盾: {_fmt(contradiction)}, 蘊含: {_fmt(entailment)}, "
        f"中立: {_fmt(neutral)}, pass={is_consistent}"
    )
    details = {
        "cosine_similarity": None if sim_score is None else float(sim_score),
        "nli_contradiction": None if contradiction is None else float(contradiction),
        "nli_entailment": None if entailment is None else float(entailment),
        "nli_neutral": None if neutral is None else float(neutral),
        "sim_threshold": SIMILARITY_THRESHOLD,
        "nli_threshold": NLI_CONTRADICTION_THRESHOLD,
        "entailment_threshold": NLI_ENTAILMENT_THRESHOLD,
        "layer1_mode": mode,
    }
    return is_consistent, details

# ====================================================
# 第二層：Top-K 群體共識與離群偵測 (嚴格排除自身 K-1 計算)
# ====================================================

def run_layer2_group_consensus(query: str, semantic_results: list):
    top_k_docs = semantic_results[:5]
    k = len(top_k_docs)
    
    if k == 0:
        empty_details = {
            "k": 0,
            "ci_score": 0.0,
            "threshold": CONSENSUS_THRESHOLD,
            "similarity_threshold": SIMILARITY_THRESHOLD,
            "nli_threshold": NLI_CONTRADICTION_THRESHOLD,
            "support_scores": [],
            "doc_answers": [],
            "relation_matrix": [],
            "cosine_matrix": [],
            "nli_contradiction_matrix": [],
            "reason": "沒有檢索文件"
        }
        return False, "目前沒有足夠資訊可可靠回答", [], empty_details

    print(f"\n[Layer 2 共識] 啟動 K={k} 群體共識 (K-1 排除自身計算)...")

    doc_answers = []
    for doc in top_k_docs:
        prompt_text = (
            "You are an expert medical AI. Read the medical case and the retrieved medical database information, "
            "and give a concise medical diagnosis, etiology, treatment, or next action as requested. "
            "Use the retrieved medical database information as evidence when answering the question. "
            "If the question mentions multiple-choice options, answer with the medical term "
            "rather than an option letter.\n\n"
            f"Medical Context: {doc.get('retrieval_text', '')}\n\n"
            f"Case: {query}\n\n"
            "Correct Answer:"
        )
        
        ans = generate_answer(query, [doc]) 
        doc_answers.append({
            "doc_id": doc.get("chunk_id", "unknown"),
            "answer": ans
        })
    
    if k < MIN_CONSENSUS_DOCS:
        details = {
            "k": k,
            "ci_score": 0.0,
            "threshold": CONSENSUS_THRESHOLD,
            "similarity_threshold": SIMILARITY_THRESHOLD,
            "nli_threshold": NLI_CONTRADICTION_THRESHOLD,
            "support_scores": [0.0] * k,
            "doc_answers": doc_answers,
            "relation_matrix": [["self" if i == j else "unknown" for j in range(k)] for i in range(k)],
            "cosine_matrix": [[1.0 if i == j else 0.0 for j in range(k)] for i in range(k)],
            "nli_contradiction_matrix": [[0.0 for _ in range(k)] for _ in range(k)],
            "reason": f"至少需要 {MIN_CONSENSUS_DOCS} 篇文件才能形成群體共識"
        }
        return False, "目前沒有足夠資訊可可靠回答", [], details

    # 建立一致性矩陣 Sij：對角線嚴格設為 0.0，排除自身
    S = np.zeros((k, k))
    relation_matrix = [["unknown" for _ in range(k)] for _ in range(k)]
    cosine_matrix = np.zeros((k, k))
    nli_contradiction_matrix = np.zeros((k, k))
    
    for i in range(k):
        for j in range(k):
            if i == j:
                S[i][j] = 0.0
                cosine_matrix[i][j] = 1.0
                nli_contradiction_matrix[i][j] = 0.0
                relation_matrix[i][j] = "self"
                continue
                
            ans_i = doc_answers[i]["answer"]
            ans_j = doc_answers[j]["answer"]
            
            vec_i = EMBED_MODEL.encode(str(ans_i))
            vec_j = EMBED_MODEL.encode(str(ans_j))
            sim = cosine_similarity(vec_i, vec_j)
            
            raw_nli = get_contradiction_score(str(ans_i), str(ans_j))
            _, _, contradiction = normalize_nli_result(raw_nli)
            
            cosine_matrix[i][j] = sim
            nli_contradiction_matrix[i][j] = contradiction
            
            if contradiction >= NLI_CONTRADICTION_THRESHOLD:
                S[i][j] = 0.0 
                relation_matrix[i][j] = "contradiction"
            elif sim >= SIMILARITY_THRESHOLD:
                S[i][j] = sim 
                relation_matrix[i][j] = "support"
            else:
                S[i][j] = 0.0 
                relation_matrix[i][j] = "unknown"
                
    # 計算共識程度 (CI) 與離群判斷：以 K-1 為基準分母
    support_scores = np.sum(S, axis=1) 
    max_index = np.argmax(support_scores)
    max_score = support_scores[max_index]
    
    ci_score = max_score / (k - 1) if k > 1 else 0.0
    print(f"[Layer 2 共識 K-1] 各答案支援分: {support_scores}")
    print(f"[Layer 2 共識 K-1] CI 共識指標: {ci_score:.4f} (門檻: {CONSENSUS_THRESHOLD})")
    
    has_consensus = bool(ci_score >= CONSENSUS_THRESHOLD)
    final_answer = "目前沒有足夠資訊可可靠回答"
    outlier_doc_ids = []

    if has_consensus:
        final_answer = doc_answers[max_index]["answer"]
        for j in range(k):
            if max_index != j and relation_matrix[max_index][j] == "contradiction":
                outlier_doc_ids.append(doc_answers[j]["doc_id"])
                
    details = {
        "k": k,
        "ci_score": float(ci_score),
        "threshold": CONSENSUS_THRESHOLD,
        "similarity_threshold": SIMILARITY_THRESHOLD,
        "nli_threshold": NLI_CONTRADICTION_THRESHOLD,
        "support_scores": support_scores.tolist(),
        "doc_answers": doc_answers,
        "relation_matrix": relation_matrix,
        "cosine_matrix": cosine_matrix.tolist(),
        "nli_contradiction_matrix": nli_contradiction_matrix.tolist(),
        "consensus_index": int(max_index),
        "reason": "已達成群體共識 (K-1 運算)" if has_consensus else "未達到群體共識門檻 (K-1 運算)"
    }
            
    return has_consensus, final_answer, outlier_doc_ids, details
