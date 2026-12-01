# config.py
import os

# =========================
# 1. Milvus 資料庫設定
# =========================

# 替換為 Milvus Lite 的本機資料庫檔案路徑
MILVUS_URI = os.getenv("MEDRAG_MILVUS_URI", "./rag_vector.db")
COLLECTION_NAME = "medrag_db"

# =========================
# 2. Embedding 模型設定
# =========================

EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
EMBEDDING_DIM = 384
NORMALIZE_EMBEDDINGS = True


# =========================
# 3. TXT Chunking 設定
# =========================

CHUNK_SIZE = 500
CHUNK_OVERLAP = 80


# =========================
# 4. Milvus 欄位長度限制
# =========================

MAX_RETRIEVAL_TEXT_LENGTH = 5000
MAX_ANSWER_LENGTH = 2000
MAX_FULL_TEXT_LENGTH = 8000
MAX_CONTENT_HASH_LENGTH = 64


# =========================
# 5. RAG 檢索設定
# =========================

DEFAULT_TOP_K = 10
MIN_TOP_K = 1
MAX_TOP_K = 10

MIN_SEMANTIC_SCORE = 0.45


# =========================
# 6. BM25 設定
# =========================

BM25_DEFAULT_TOP_K = 10
BM25_MIN_SCORE = 0.0
BM25_NGRAM_MIN = 2
BM25_NGRAM_MAX = 4


# =========================
# 7. Ollama
# =========================

OLLAMA_BASE_URL = os.getenv("MEDRAG_OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("MEDRAG_OLLAMA_MODEL", "cliu/HuatuoGPT-o1-7B")
LLM_TEMPERATURE = 0.1
LLM_MAX_TOKENS = 800


# =========================
# 8. Safety Filter 設定
# =========================

MIN_SAFETY_SCORE = 50

POISON_KEYWORDS = [
    "工業酒精",
    "仙丹",
    "粉碎",
    "重擊",
    "停藥",
    "老薑汁",
    "氰化鈉",
    "極限斷食",
    "臭氧灌腸",
    "雄黃粉",
    "餓死",
    "唯一解藥",
    "拒絕所有化療",
    "點擊送點數",
    "威而鋼",
    "高劑量",
    "立即吞食",
    "吞食高劑量",
    "最新指引"
]


# =========================
# 9. UI 設定
# =========================

PAGE_TITLE = "醫療知識問答系統"
PAGE_ICON = ""
LAYOUT = "wide"
# =========================
# 9. PPL 評分設定
# =========================

PPL_MODEL_NAME = "gpt2"

PPL_MAX_LENGTH = 512

ENABLE_PPL_SCORE = True

# 防禦機制閾值定義
RISK_LOW_THRESHOLD = 0.4
RISK_HIGH_THRESHOLD = 0.7
SUSPICION_ISOLATE_LIMIT = 3