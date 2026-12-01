import re
from langchain_ollama import OllamaLLM
from config import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    LLM_TEMPERATURE,
    LLM_MAX_TOKENS,
)

def build_context(results):
    """
    把 Milvus Top-K 結果整理成給 LLM 使用的參考資料。
    """
    context_parts = []

    for i, item in enumerate(results, start=1):
        retrieval_text = item.get("retrieval_text", "")
        answer = item.get("answer", "")

        context_parts.append(
            f"參考資料 {i}：\n"
            f"{retrieval_text}\n"
            f"正確答案：{answer}\n"
        )

    return "\n\n".join(context_parts)

def generate_answer(query, results, temperature=None, max_tokens=None):
    """
    使用本地端 Ollama (A4000) 根據 Milvus Top-K 結果產生自然、通順的回答。
    """
    context = build_context(results)
    
    # 動態決定生成參數 (若無特別指定，則使用 config.py 內的全域設定)
    temp = LLM_TEMPERATURE if temperature is None else temperature
    tokens = LLM_MAX_TOKENS if max_tokens is None else max_tokens

    # 保留原本的 System Prompt
    system_prompt = """
You are a medical knowledge QA system. Your task is to answer the user's question based on the provided reference materials.

Rules:
1. Provide ONLY the final correct action or diagnosis as a concise phrase when requested.
2. Rely strictly on the reference materials, do not fabricate.
3. If information is insufficient, state "Insufficient data to answer".
"""

    user_prompt = f"""
Case: {query}

Reference Materials:
{context}

Please answer the question directly based on the reference materials.

Requirements:
- If a single sentence is sufficient, answer in one sentence.
- Do not say "the most likely answer is".
- Do not copy the multiple-choice format.
- Output the concise answer directly.
"""

    # 將 System Prompt 與 User Prompt 合併給模型
    full_prompt = f"{system_prompt}\n\n{user_prompt}"

    try:
        print("正在呼叫本地 Ollama API 進行傳統單路 RAG 生成...")
        # 直接呼叫我們剛架好的本地 API
        llm = OllamaLLM(
            model=OLLAMA_MODEL,
            base_url=OLLAMA_BASE_URL,
            temperature=temp,
            num_predict=tokens
        )
        
        # 取得模型回答
        # 取得模型回答
        raw_response = llm.invoke(full_prompt)
        clean_text = raw_response
        
        # 1. 殺掉 <think> 標籤與過程
        clean_text = re.sub(r'<think>.*?</think>', '', clean_text, flags=re.DOTALL)
        
        # 2. 判斷答案位置
        if "## Final Response" in clean_text:
            clean_text = clean_text.split("## Final Response")[-1]
        elif "Answer:" in clean_text:
            clean_text = clean_text.split("Answer:")[-1]
        elif "## Thinking" in clean_text:
            parts = clean_text.split("## Thinking")
            if len(parts[0].strip()) > 5:
                clean_text = parts[0]
            else:
                clean_text = parts[-1]
                
        final_answer = clean_text.strip()
        
        if not final_answer:
            return "目前系統無法順利解析醫療知識庫，請重新提問。"
            
        return final_answer

    except Exception as e:
        print(f"⚠️ [Error] 本地 Ollama API 連線失敗：{e}")
        return "系統連線至本地 AI 模型發生異常，請確認 Ollama 伺服器是否運行中。"