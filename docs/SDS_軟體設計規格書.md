# MedRAG 軟體設計規格書（SDS）

## 1. 系統範圍

MedRAG 為醫療問答研究原型。系統包含知識庫檢索、兩條答案生成路徑、兩層答案檢查、文件隔離與稽核介面。新版增加 TXT 上傳前的文件完整性提示，並提供可獨立驗證該模型的離線介面。

## 2. 元件與介面

| 元件 | 程式 | 輸入與輸出 |
| --- | --- | --- |
| Streamlit 介面 | `system/web.py`、`ui_theme.py` | 查詢與 Top-K 設定，輸出參考文件、答案與防禦狀態。管理介面可上傳 TXT、處理隔離項目及匯出稽核紀錄。 |
| 知識庫 | `batch_import.py`、`chunker.py`、`vector_store.py` | 從 JSONL 或 UTF-8 TXT 取得片段，保存片段、來源及嵌入至 Milvus。 |
| 檢索 | `bm25_store.py`、`ppl_scorer.py` | 從 Milvus 建立記憶體 BM25 索引。防禦開啟時排除隔離項目並以 PPL 參與重排。 |
| 答案生成與一致性 | `dual_agent.py`、`llm_client.py`、`defense_module.py`、`nli_evaluator.py` | Ollama 產生答案。嵌入向量與 NLI 提供第一、第二層檢查所需的相似度和語意關係。 |
| 稽核 | `defense_memory.py` | SQLite 保存疑似文件、稽核事件及人工審查結果。 |
| 文件完整性模型 | `integrity.py`、`models/integrity_nb.json` | 從來源驗證、SHA-256 狀態、人工審查三項資料得到風險分數與類別。 |
| 離線完整性介面 | `preview.py`、`experiment/run.py` | 使用相同權重執行 HTTP 表單或命令列推論。 |

## 3. 問答及文件流

```mermaid
flowchart TD
  Q[研究問題] --> B[BM25 檢索]
  Q --> A[路徑 A]
  B --> R[路徑 B]
  A --> L1[第一層一致性檢查]
  R --> L1
  L1 -->|一致| O[輸出路徑 B 回答]
  L1 -->|未通過| L2[第二層群體共識]
  L2 --> F[輸出共識或資訊不足提示]
  L2 --> S[SQLite 稽核與隔離]
  S --> B
  T[TXT 與完整性資訊] --> I[顯示完整性提示]
  I --> H[管理員決定是否匯入]
  H --> M[Milvus]
  M --> B
```

- 防禦標準模式使用 Top-1 文件生成路徑 B，路徑 A 只輸入問題。第一層要求 Cosine ≥ 0.70、NLI 蘊含 ≥ 0.70、NLI 矛盾 < 0.70。
- 第二層最多取前 5 筆，至少需要 3 筆。各文件獨立生成答案，逐對比較並排除自己，最高的平均支持度達 0.60 時輸出共識。系統可累積離群文件的疑似紀錄，達到 3 次高風險紀錄的門檻進入隔離，管理介面提供後續處置。
- 無防禦模式以原始 BM25 檢索並走路徑 B，供研究對照。
- 上傳頁面用原始檔案位元組比對使用者提供的預期 SHA-256。完整性模型提供複核提示，匯入決定由操作員作成。原始問答防禦以檢索及答案訊號運作。

## 4. 資料與參數

Milvus collection 名稱是 `medrag_db`，片段包含 ID、文件 ID、父節點 ID、狀態、來源欄位、正文、內容雜湊及 384 維嵌入。SQLite 檔案預設是 `system/defense_memory.db`。首次啟動可建立空的資料庫。匯入正式測試語料後，從該資料庫重建 BM25 索引。

完整性分類器使用帶 Laplace 平滑的類別型 Naive Bayes。參數為一組類別對數先驗，以及各類別下每個特徵取值的條件對數機率。推論加總對數機率後正規化，風險分數達 0.5 時回傳 `malicious`，其餘回傳 `benign`。JSON 參數附訓練資料雜湊、樣本數、群組和格式版本。

## 5. 外部模型與部署

| 角色 | 識別碼 | 提供方式 |
| --- | --- | --- |
| 文件完整性分類 | `models/integrity_nb.json` | 隨包附上已訓練參數 |
| 問答生成 | `cliu/HuatuoGPT-o1-7B` | 由 Ollama 提供，可透過環境變數指定 |
| 嵌入 | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | 首次載入時取得或使用本機快取 |
| 自然語言推論 | `cross-encoder/nli-deberta-v3-base` | 首次使用時取得或使用本機快取 |
| 困惑度 | `gpt2` | 首次使用時取得或使用本機快取 |

預設部署於本機。Streamlit 的 `role` 查詢參數控制頁面顯示，沒有身分驗證功能。原系統以字面比對自動評分，NLI 及共識判定可能出現誤判。完整性分數來自合成資料，不能判定內容真偽、實際惡意性或醫療正確性。

- [Ollama 模型](https://ollama.com/cliu/HuatuoGPT-o1-7B)
- [Milvus Lite 2.5 本機部署](https://milvus.io/docs/v2.5.x/milvus_lite.md)
