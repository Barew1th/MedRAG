# MedRAG 系統操作手冊（MU）

## 1. 啟動離線完整性頁面

解壓縮後，開啟終端並進入包含 `README.md` 的 `MedRAG` 目錄。使用 Python 3.10 以上執行。

```bash
python3 -m system.preview
```

瀏覽器開啟 `http://127.0.0.1:8765`，選擇來源驗證、校驗結果及人工審查狀態，再按「檢查」。這個介面使用同一份已訓練的完整性模型。預覽只接收中繼資料。終端按 Ctrl+C 停止。

## 2. 安裝完整問答系統

以下完整系統指令以 macOS Apple Silicon 或 Linux、Python 3.10 至 3.12 為設定目標。需有足夠空間下載 Ollama 模型及 Hugging Face 模型，首次載入需能連線或已有快取。

在一個終端啟動 Ollama。若 Ollama 已透過應用程式或服務啟動，可直接進到下一步。

```bash
ollama serve
```

另開終端，在 `MedRAG` 目錄安裝模型及套件。

```bash
ollama pull cliu/HuatuoGPT-o1-7B
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r system/requirements.txt
```

## 3. 建置知識庫並啟動

在相同的虛擬環境執行。

```bash
cd system
python batch_import.py --dry-run
python batch_import.py
python -m streamlit run web.py
```

`--dry-run` 僅檢查 JSONL。正式匯入預設讀取 `../data/knowledge`，寫入 `system/rag_vector.db`，並建立可供檢索的資料。語料有 15,202 筆。交付包提供 JSONL 來源以重建知識庫，附件舊版 Milvus 和稽核資料庫未納入。第一次計算嵌入需等候。也可略過匯入、先啟動空庫，再從管理頁匯入少量經審查的 TXT。

開啟 `http://127.0.0.1:8501`。若出現嵌入、NLI 或 GPT-2 載入錯誤，檢查模型快取與網路。若生成失敗，執行 `ollama list` 檢查模型，並確認服務已啟動。

| 環境變數 | 預設值 |
| --- | --- |
| `MEDRAG_OLLAMA_URL` | `http://127.0.0.1:11434` |
| `MEDRAG_OLLAMA_MODEL` | `cliu/HuatuoGPT-o1-7B` |
| `MEDRAG_MILVUS_URI` | `./rag_vector.db` |
| `MEDRAG_AUDIT_DB` | `defense_memory.db` |

批次匯入與網站使用同一個 Milvus 檔時，先停止網站再匯入，以免兩個程序同時開啟該檔案。需要保留工作資料時，停止網站後備份兩個資料庫。重建資料庫和清除稽核會刪除資料。

## 4. 網站操作

1. 使用者從側邊欄選「使用者問答」，輸入研究測試題並提交。Top-K 預設 5，調整後可觀察檢索來源和防禦過程。
2. 開啟管理頁 `http://127.0.0.1:8501/?role=admin`。在「文件上傳與 Chunking」選擇 UTF-8 TXT，並選填文件來源與審查狀態、來自可信來源的 SHA-256。頁面顯示校驗結果與複核分數。完成檢查後，再由操作員決定是否存入 Milvus。
3. 在隔離區查看依據並處理疑似文件。在「稽核 Log」篩選紀錄及匯出 CSV 或 JSON。
4. `role` 只切換頁面。此介面預設綁定本機，適合在單機實驗環境操作。

## 5. 驗證範圍

此包已用記憶體測試離線頁面的 HTTP 請求與回應，並驗證 CLI、權重與訓練評估流程，以及知識庫匯入格式。本次環境禁止綁定本機連接埠，瀏覽器連線尚未實測。完整問答系統需使用安裝完成的套件和外部模型。本次未取得可用的完整依賴和模型服務，尚未完成真實模型問答測試。

- [Ollama 模型下載](https://ollama.com/cliu/HuatuoGPT-o1-7B)
- [Milvus Lite 2.5 安裝文件](https://milvus.io/docs/v2.5.x/milvus_lite.md)
