# MedRAG 系統與實驗

本包整理自提供的 `web_app.zip`，收錄現行 Streamlit 系統的執行入口、知識庫、MedQA 評估資料，以及新增的上傳前文件完整性模型。以下指令自本檔所在目錄執行。

## 快速啟動

使用 Python 3.10 以上即可啟動離線完整性頁面，開啟終端顯示的 `http://127.0.0.1:8765`。

```bash
python3 -m system.preview
```

完整 Streamlit 問答系統需先準備 Python 套件、Milvus Lite、Ollama 及其模型。安裝、知識庫建置與問答流程見 [系統操作手冊 MU](docs/MU_系統操作.md)。

## MedQA 500 題評估

基準知識庫 TXT、題庫和防禦消融指令見 [MedQA 500 題資料](data/medqa_500_experiment/README.md) 與 [實驗操作手冊](docs/MU_實驗操作.md#4-medqa-500-題防禦消融評估)。

## 檔案位置

| 交付項目 | 位置 |
| --- | --- |
| MedRAG 主程式與知識庫匯入程式 | `system/web.py`、`system/batch_import.py` |
| 軟體設計規格書 SDS | [SDS](docs/SDS_軟體設計規格書.md) |
| 系統操作手冊 MU | [系統操作手冊 MU](docs/MU_系統操作.md) |
| 實驗操作手冊 MU | [實驗操作手冊 MU](docs/MU_實驗操作.md) |
| 合成資料產生、前處理、訓練、評估、執行 | `experiment/generate_dataset.py`、`preprocess.py`、`train.py`、`evaluate.py`、`run.py` |
| 經訓練且已接入系統的參數 | `models/integrity_nb.json` |
| 良性／惡意完整性資料、原始醫療語料、MedQA | [資料集說明](data/README.md) |
| 原始 MedQA 批次評估與歷史摘要 | `system/batch_eval_web.py`、`reports/original_medqa_summary.csv` |
| 本次產生的完整性評估表與逐筆結果 | `reports/integrity_metrics.json`、`reports/integrity_predictions.jsonl` |

已執行合成資料前處理、訓練、評估、CLI 推論、離線頁面 HTTP 處理函式及原始語料的匯入格式驗證。此環境禁止綁定本機連接埠，瀏覽器連線尚未實測。完整 Streamlit 醫療問答需在有套件與外部模型的環境進行端到端驗證。
