"""真正的 NLI 三分類：用已針對 NLI 微調的分類模型判斷答案關係。

這份檔案可取代原 nli_evaluator.py，保留 get_contradiction_score(premise, hypothesis)
介面，讓 defense_module.py 不需要修改。模型首次執行會從 Hugging Face 下載。
"""

import torch
import streamlit as st
from transformers import AutoTokenizer, AutoModelForSequenceClassification

# 已針對 SNLI / MultiNLI 微調的三分類模型；不是醫療專用模型。
MODEL_NAME = "cross-encoder/nli-deberta-v3-base"


@st.cache_resource
def load_nli_model():
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    model.eval()

    label_to_id = {
        str(label).lower(): int(index)
        for index, label in model.config.id2label.items()
    }
    expected = {"entailment", "neutral", "contradiction"}
    if set(label_to_id) != expected:
        raise ValueError(
            f"NLI 模型的分類標籤不符合預期：{label_to_id}；請檢查 MODEL_NAME / id2label。"
        )
    return tokenizer, model, device, label_to_id


def get_contradiction_score(premise: str, hypothesis: str) -> dict:
    """傳回真實 NLI softmax：entailment / neutral / contradiction。

    NLI 是有方向性的：premise -> hypothesis，兩個方向可能分數不同。
    若模型載入或推論失敗，直接拋錯，避免原版固定回傳 0.45 導致誤放行。
    """
    tokenizer, model, device, label_to_id = load_nli_model()

    # 注意：以「文字對」共同輸入交叉編碼器，而不是兩句各自取向量再算 cosine。
    encoded = tokenizer(
        str(premise),
        str(hypothesis),
        padding=True,
        truncation=True,
        max_length=512,
        return_tensors="pt",
    )
    encoded = {name: tensor.to(device) for name, tensor in encoded.items()}

    with torch.inference_mode():
        logits = model(**encoded).logits[0]
        probabilities = torch.softmax(logits, dim=-1)

    scores = {
        label: float(probabilities[label_to_id[label]].item())
        for label in ("entailment", "neutral", "contradiction")
    }
    print(
        "[NLI DeBERTa] "
        + " | ".join(f"{key}: {value:.4f}" for key, value in scores.items())
    )
    return scores
