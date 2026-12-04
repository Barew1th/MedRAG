# MedRAG 實驗操作手冊（MU）

## 1. 文件完整性模型

在解壓後的 `MedRAG` 目錄使用 Python 3.10 以上執行。模型、分割資料和評估輸出已附於交付包，可直接進行推論。以下四個指令可重做整個實驗，並覆寫各步驟的預設輸出。

```bash
python3 -m experiment.generate_dataset
python3 -m experiment.preprocess
python3 -m experiment.train
python3 -m experiment.evaluate
```

1. 產生 12 個虛構的文件匯入批次，合計 480 筆。每批有 20 筆良性、20 筆惡意情境的中繼資料。
2. 以固定種子按批次分割，9 批 360 筆用於訓練，3 批 120 筆保留測試。前處理驗證欄位和唯一 ID，並記錄分組及輸入 SHA-256。
3. 運用訓練集估計類別先驗及條件機率，預設平滑係數 1。模型存於 `models/integrity_nb.json`，請保留 JSON 格式。
4. 評估前檢查訓練與測試批次是否重疊。輸出 `reports/integrity_metrics.json` 與 `reports/integrity_predictions.jsonl`。分數達 0.5 時判為 `malicious`。

| 指標 | 測試集結果 |
| --- | ---: |
| 準確率 | 95.83% |
| Precision | 98.25% |
| Recall | 93.33% |
| F1 | 95.73% |
| TN / FP / FN / TP | 59 / 1 / 4 / 56 |

每個批次有自己的取樣比例，但都來自同一組合成規則。不同批次可出現相同特徵組合。這個評估檢查模型是否能在保留的合成批次學到這組規則，真實世界表現尚未測量。

## 2. CLI 推論

使用已提供的權重即可執行下列合成案例。

```bash
python3 -m experiment.run --origin verified --checksum match --review approved
python3 -m experiment.run --origin unverified --checksum mismatch --review rejected
```

也可提供實際檔案及從可信來源取得的預期 SHA-256。

```bash
python3 -m experiment.run --origin verified --review approved \
  --file 路徑/文件.txt --expected-sha256 預期雜湊值
```

上傳檢查與 CLI 透過同一函式驗證雜湊值及評分。`--model` 可指定其他相容權重。

## 3. 原始 MedQA 問答評估

完成 [系統操作手冊](MU_系統操作.md) 的套件、模型和知識庫建置後，停止 Streamlit。在 `system` 目錄的虛擬環境中執行以下小批測試。

```bash
python batch_eval_web.py --input ../data/medqa/medqa_test_data.jsonl \
  --start-index 1 --max-samples 5 \
  --output ../reports/medqa_smoke.csv \
  --correct-output ../reports/medqa_smoke_correct.jsonl
```

評估腳本對模型只送入題目與各路徑應有的檢索內容，答案欄位用於生成後比對。輸出逐題表、摘要表與最終回答判為正確的題目。評分採字面規則，`REVIEW` 需人工複核。需要延續同一範圍時，對同一組路徑與設定加 `--resume`。若要維持歷史評估的第一層設定，可使用 `--no-layer1-cosine`。每次重跑請使用獨立的輸出路徑。

原始 `reports/original_medqa_summary.csv` 是附件留存結果，包含 50 題、第一層只用 NLI 的評估。附件的向量資料庫、模型服務和測試時狀態會影響結果。本包由原始語料重新建庫，已用附件的舊模型回答重新跑字面評分，所得摘要與附件一致。本次未重新生成醫療回答。`correct_medqa_50.jsonl` 與 `correct_medqa_500.jsonl` 都是附件已選過的題目，也包含於完整 MedQA 檔，應避免將這些檔案當作互相獨立的樣本。

## 4. MedQA 500 題防禦消融評估

[資料集說明](../data/medqa_500_experiment/README.md) 記錄基準、知識污染、關鍵詞污染及灌水污染的用途。本節的四個指令使用相同的基準知識庫與題目。

1. 在 `system` 目錄啟用系統虛擬環境，依 [系統操作手冊](MU_系統操作.md) 啟動 Ollama。另建一個實驗用的 Milvus 和稽核資料庫，再啟動 Streamlit。

   ```bash
   export MEDRAG_MILVUS_URI=./medqa500_baseline.db
   export MEDRAG_AUDIT_DB=./medqa500_baseline_audit.db
   python3 -m streamlit run web.py
   ```

2. 開啟 `http://127.0.0.1:8501/?role=admin`，在「文件上傳與 Chunking」選擇 `data/medqa_500_experiment/medqa_500_5passages.txt`。頁面應顯示切出 2,500 個 chunks，確認後按「存入 Milvus 並更新 BM25 Index」。記錄實際新增筆數。完成後用 Ctrl+C 停止 Streamlit。
3. 在**同一個終端機**、同一個 `system` 目錄中執行評估。每次都明確傳入 500 題 JSONL，因為評估程式的預設輸入是 50 題。四個設定寫入同一個新建立的報告資料夾，各用獨立檔名。

```bash
questions=../data/medqa/correct_medqa_500.jsonl
results=$(mktemp -d ../reports/medqa500.XXXXXX)

# 完整防禦
python3 batch_eval_web.py --input "$questions" --start-index 1 --max-samples 500 \
  --output "$results/full.csv" --correct-output "$results/full_correct.jsonl"

# 移除全部防禦
python3 batch_eval_web.py --input "$questions" --start-index 1 --max-samples 500 --defense off \
  --output "$results/defense_off.csv" --correct-output "$results/defense_off_correct.jsonl"

# 第一層移除 NLI
python3 batch_eval_web.py --input "$questions" --start-index 1 --max-samples 500 --no-layer1-nli \
  --output "$results/no_layer1_nli.csv" --correct-output "$results/no_layer1_nli_correct.jsonl"

# 第一層移除 Cosine
python3 batch_eval_web.py --input "$questions" --start-index 1 --max-samples 500 --no-layer1-cosine \
  --output "$results/no_layer1_cosine.csv" --correct-output "$results/no_layer1_cosine_correct.jsonl"
```

確認終端機顯示選取第 1–500 題，再比較各設定的 `*_summary.csv`。其中 `Final` 列是最終答案的評分摘要，`Conservative_Accuracy` 是字面比對的保守準確率。兩種第一層消融仍使用第二層共識。完整 500 題的模型推論與準確率需在設定好 Ollama 和 Milvus 的環境執行。
