# 資料集說明

| 位置 | 內容 | 筆數 |
| --- | --- | ---: |
| `integrity/raw.jsonl` | 合成文件完整性資料 | 480 |
| `integrity/processed/train.jsonl` | 訓練集，良性 180、惡意情境 180 | 360 |
| `integrity/processed/test.jsonl` | 保留測試集，良性 60、惡意情境 60 | 120 |
| `integrity/processed/splits.json` | 資料分割群組、種子及原始檔雜湊 | — |
| `knowledge/*.jsonl` | 附件原有的醫療知識庫語料，175 檔 | 15,202 |
| `medqa/medqa_test_data.jsonl` | 附件原有的 MedQA 題目和答案 | 10,178 |
| `medqa/correct_medqa_50.jsonl` | 附件選取的 50 題 | 50 |
| `medqa/correct_medqa_500.jsonl` | 附件選取的 500 題 | 500 |

[MedQA 500 題檢索與評估資料](medqa_500_experiment/README.md) 包含 2,500 段基準語料，以及污染情境的檔案說明。

## 文件完整性資料

每行是一個獨立的 JSON 物件。資料由 `experiment/generate_dataset.py` 以固定種子 924 產生。兩個類別都是合成中繼資料，正類表示虛構的惡意篡改情境。紀錄只含欄位狀態，沒有原始惡意文本、可執行程式或醫療內容。

| 欄位 | 定義 |
| --- | --- |
| `id` | 樣本唯一識別碼 |
| `cohort` | 虛構的匯入批次，供分割使用 |
| `label` | `benign` 或 `malicious` |
| `origin` | `verified`、`unverified` 或 `unknown` |
| `checksum` | `match`、`mismatch` 或 `unavailable` |
| `review` | `approved`、`pending` 或 `rejected` |

只有 `origin`、`checksum`、`review` 進入分類模型。知識庫和 MedQA 資料用於原始完整問答及其評估，不參與新增分類器的訓練。

## 附件語料

知識庫語料保留附件的 `canonical_url`、`publisher`、`license` 和其他來源欄位。各篇節錄的授權不同，使用時以原文及來源所列條件為準。MedQA 的子檔都與完整檔重疊，適合重現附件的測試設定。
