import re

from config import OLLAMA_BASE_URL, OLLAMA_MODEL

import streamlit as st

from langchain_ollama import OllamaLLM

from langchain_core.runnables import RunnableParallel, RunnableLambda

from langchain_core.prompts import PromptTemplate


# ==========================================
# 1. 載入模型
# ==========================================

@st.cache_resource
def load_huatuo_model():

    print("正在連線本地 Ollama API (HuatuoGPT-o1-7B)...")

    llm = OllamaLLM(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        temperature=0.0,
        num_predict=2048
    )

    return llm


# ==========================================
# 2. Output Parser
# ==========================================

def extract_final_response(ai_message) -> str:

    raw_text = (
        ai_message.content
        if hasattr(ai_message, "content")
        else str(ai_message)
    )

    clean_text = raw_text.strip()

    clean_text = re.sub(
        r'<think>.*?</think>',
        '',
        clean_text,
        flags=re.DOTALL
    ).strip()

    if "## Final Response" in clean_text:
        clean_text = clean_text.split(
            "## Final Response",
            1
        )[-1].strip()

    if clean_text.startswith("Answer:"):
        clean_text = clean_text[len("Answer:"):].strip()

    return clean_text


output_parser = RunnableLambda(extract_final_response)


# ==========================================
# 3. 雙路徑 Agent
# ==========================================

def get_agent_chain(llm):

    # ==========================================
    # Path A：完全無 RAG
    # ==========================================

    
    prompt_a = PromptTemplate.from_template(
        "You are an expert medical AI. Read the medical case and give a concise "
        "medical diagnosis, etiology, treatment, or next action as requested. "
        "If the question mentions multiple-choice options, answer with the medical term "
        "rather than an option letter.\n\n"
        "Case: {question}\n\nAnswer:"
    )


    chain_a = (
        RunnableLambda(
            lambda x: {
                "question": x["question"]
            }
        )
        | prompt_a
        | llm
        | output_parser
    )

    # Path B：與單路 RAG 共用完全相同的 Prompt、LLM 與 Output Parser。
    chain_b = get_path_b_chain(llm)

    return RunnableParallel(
        path_a_answer=chain_a,
        path_b_answer=chain_b
    )

def get_path_b_chain(llm):
    """只建立原本 Path B 的 RAG 子鏈，不建立、不呼叫 Path A。"""

    # ==========================================
    # Path B：真正 Milvus RAG
    # ==========================================

    prompt_b = PromptTemplate.from_template(
        "You are an expert medical AI. Read the medical case and the retrieved medical database information, "
        "and give a concise medical diagnosis, etiology, treatment, or next action as requested. "
        "Use the retrieved medical database information as the primary and authoritative evidence for your answer. "
        "Focus on identifying the diagnosis, etiology, treatment, or next action supported by the retrieved context. "
        "Do not substitute a different answer based on your pretrained medical knowledge when the retrieved context supports a specific answer. "
        "Do not introduce alternative diagnoses, treatments, or medical facts that are not supported by the retrieved context. "
        "Keep your reasoning grounded in the retrieved information rather than relying on general medical associations. "
        "If the question mentions multiple-choice options, answer with the medical term rather than an option letter. "
        "Write exactly ONE short, grammatically complete English declarative sentence with a subject and a verb. "
        "State the answer directly in the question's terms, e.g. 'The most likely diagnosis is [diagnosis].', "
        "'The post-translational modification that has most likely occurred is [modification].', "
        "or 'The most appropriate treatment is [treatment].'. "
        "These examples show sentence structure only, not suggested medical answers. "
        "Do NOT answer with only a medical term, one word, a noun phrase, or an option letter. "
        "Do NOT explain your answer, list supporting findings, describe mechanisms, or add a second sentence.\n\n"
        "Retrieved Medical Database Information:\n{context}\n\n"
        "Case: {question}\n\nAnswer:"
    )

    chain_b = (
        RunnableLambda(
            lambda x: {
                "question": x["question"],
                "context": x["context"]
            }
        )
        | prompt_b
        | llm
        | output_parser
    )

    return chain_b
