# ppl_scorer.py

import math
import sys
from functools import lru_cache

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

from config import (
    PPL_MODEL_NAME,
    PPL_MAX_LENGTH,
)


def get_device():
    """Auto-detect the fastest available device."""
    if torch.cuda.is_available():
        return torch.device("cuda")
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


@lru_cache(maxsize=1)
def load_ppl_model():
    """Load and cache the causal language model used for English PPL."""
    device = get_device()
    tokenizer = AutoTokenizer.from_pretrained(PPL_MODEL_NAME)
    model = AutoModelForCausalLM.from_pretrained(PPL_MODEL_NAME)
    model.to(device)
    model.eval()
    return tokenizer, model


def _effective_context_length(tokenizer, model) -> int:
    """Use the smaller of config max length and the model's context window."""
    limits = [int(PPL_MAX_LENGTH)]

    model_limit = getattr(model.config, "max_position_embeddings", None)
    if model_limit is None:
        model_limit = getattr(model.config, "n_positions", None)
    if isinstance(model_limit, int) and model_limit > 0:
        limits.append(model_limit)

    tokenizer_limit = getattr(tokenizer, "model_max_length", None)
    # Some tokenizers use a huge sentinel value when no practical limit is set.
    if isinstance(tokenizer_limit, int) and 0 < tokenizer_limit < 100000:
        limits.append(tokenizer_limit)

    return max(8, min(limits))


@lru_cache(maxsize=1024)
def calculate_ppl(text: str):
    """
    Calculate standard perplexity (PPL) for English text.

    PPL = exp(mean negative log-likelihood)

    Important:
    - No artificial short-sentence smoothing.
    - No arbitrary clipping/remapping of high PPL values.
    - Long text is evaluated with a sliding window instead of simply truncating
      everything after PPL_MAX_LENGTH.
    """
    if not text or not text.strip():
        return None

    try:
        tokenizer, model = load_ppl_model()
        device = get_device()
        max_length = _effective_context_length(tokenizer, model)
        stride = max(1, max_length // 2)

        encodings = tokenizer(text, return_tensors="pt")
        input_ids_all = encodings["input_ids"].to(device)
        seq_len = input_ids_all.size(1)

        # Too few tokens do not provide a useful PPL estimate.
        if seq_len < 4:
            return None

        nll_sum = 0.0
        scored_tokens = 0
        prev_end = 0

        with torch.no_grad():
            for begin in range(0, seq_len, stride):
                end = min(begin + max_length, seq_len)

                # Score only tokens that were not already scored in the previous window.
                target_len = end - prev_end
                if target_len <= 0:
                    if end >= seq_len:
                        break
                    continue

                input_ids = input_ids_all[:, begin:end]
                target_ids = input_ids.clone()

                # Ignore overlapping context tokens in the loss.
                if target_len < input_ids.size(1):
                    target_ids[:, :-target_len] = -100

                attention_mask = torch.ones_like(input_ids, device=device)

                outputs = model(
                    input_ids=input_ids,
                    attention_mask=attention_mask,
                    labels=target_ids,
                )

                loss = outputs.loss
                if not torch.isfinite(loss):
                    return None

                # HF causal-LM loss is an average over unmasked target tokens.
                nll_sum += float(loss.item()) * target_len
                scored_tokens += target_len
                prev_end = end

                if end >= seq_len:
                    break

        if scored_tokens <= 0:
            return None

        mean_nll = nll_sum / scored_tokens

        # exp(709) is close to float overflow; this is only a numerical guard.
        if mean_nll >= 700:
            return float("inf")

        ppl = math.exp(mean_nll)
        return float(ppl)

    except Exception as e:
        print(f"PPL calculation failed: {e}", file=sys.stderr)
        return None


def normalize_ppl_scores(ppl_values, invalid_score: float = 0.5):
    """
    Convert a group of raw PPL values into 0-1 fluency scores for reranking.

    Higher score = relatively more fluent/easier for the same LM to predict.
    Lower PPL therefore becomes a higher fluency score.

    We normalize log(PPL), not raw PPL, because PPL is exponential.
    The normalization is RELATIVE TO THE CURRENT CANDIDATE SET, which avoids
    hard-coding unreliable universal PPL thresholds.

    Example:
        raw PPL:       [20, 50, 200]
        fluency score: [1.0, ..., 0.0]

    If all valid PPL values are identical, every valid item receives 0.5 so
    PPL does not change their relative ranking.
    """
    values = list(ppl_values)
    valid_logs = [
        math.log(float(v))
        for v in values
        if v is not None and math.isfinite(float(v)) and float(v) > 0
    ]

    if not valid_logs:
        return [invalid_score for _ in values]

    lo = min(valid_logs)
    hi = max(valid_logs)

    if math.isclose(lo, hi, rel_tol=1e-12, abs_tol=1e-12):
        return [
            0.5 if v is not None and math.isfinite(float(v)) and float(v) > 0 else invalid_score
            for v in values
        ]

    scores = []
    for v in values:
        if v is None or not math.isfinite(float(v)) or float(v) <= 0:
            scores.append(invalid_score)
            continue

        log_ppl = math.log(float(v))
        score = 1.0 - ((log_ppl - lo) / (hi - lo))
        scores.append(max(0.0, min(1.0, float(score))))

    return scores


def explain_ppl(ppl):
    """
    Explain raw PPL without pretending that one universal threshold defines
    grammaticality or medical quality.
    """
    if ppl is None:
        return "Unable to calculate"
    if not math.isfinite(float(ppl)):
        return "PPL overflow / extremely unpredictable for the current language model"

    return (
        f"PPL={float(ppl):.2f}. Lower PPL means the text is easier for the current "
        "English causal language model to predict. Compare PPL only under the same "
        "model and similar text domain; PPL is not a factual-correctness score."
    )
