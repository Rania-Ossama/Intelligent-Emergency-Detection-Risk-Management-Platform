# Egyptian Arabic ASR Experiments

Benchmarking and LoRA fine-tuning results for Egyptian Arabic (`arz`) speech-to-text, done as part of the ASR research and implementation task.

---

## 1. Dataset Review

- **Use:** `MightyStudent/Egyptian-ASR-MGB-3` (~16h Egyptian Arabic with transcripts, free on Hugging Face) and `QCRI/DACS` (~1.5h MSA/Egyptian code-switching, free).
- **Skip:** `arbml/BAVED` (only 7 movie-review words) and the paid \$40 IEEE DataPort EAED dataset (emotion recognition, not needed when MGB-3 and DACS are free).

---

## 2. Model Benchmark Results

Evaluated on **50 held-out clips** from `MightyStudent/Egyptian-ASR-MGB-3` using standardized Arabic text normalization (`arabic_metrics.py`):

| Model | WER (%) | CER (%) | Avg Latency / Clip |
|---|---|---|---|
| **Whisper Large-v3-Turbo (LoRA fine-tuned)** | **37.57** | **18.14** | **1.187s** |
| Whisper Large-v3 Egyptian LoRA (`AbdelrahmanHassan`) | 46.40 | 23.33 | 10.504s |
| Whisper Large-v3-Turbo (zero-shot) | 48.20 | 27.07 | 1.254s |
| Whisper Small Egyptian Code-Switched (`IbrahimAmin`) | 63.01 | 31.39 | 2.534s |
| MMS-1B (`facebook/mms-1b-all`, `ara` adapter) | 78.86 | 38.25 | 0.206s |

### Fine-Tuning Details (`openai/whisper-large-v3-turbo`)

- Trained with LoRA (`r=16`, `alpha=32`, 13.9M trainable params / 1.69% of model) on `1,000` MGB-3 clips (`100` validation clips, `2` epochs, `NVIDIA L4 GPU`).
- Validation WER progression: `35.80%` (step 50) -> `32.95%` (step 100) -> `32.82%` (step 126).
- Result: Cut held-out WER by **10.63 points** (`48.20%` -> **`37.57%`**) and runs **8.8x faster** than `Whisper Large-v3 Egyptian LoRA`.
- Fine-tuned merged weights (`whisper-turbo-egyptian-merged.zip`, 1.2 GB) were saved externally (not committed to git due to size).

---

## 3. Next Steps for Team Alignment

1. **Dalia and Omar:** Run candidate models (such as **Voxtral**) on the same `MightyStudent/Egyptian-ASR-MGB-3` test split using `arabic_metrics.py` so WER, CER, and latency are directly comparable.
2. **Final Selection:** Compare everyone's results together and pick the winning ASR model.
3. **Backend Integration:** Convert/plug the selected model into `Backend/emergencies/strategies/speech_to_text/` so `/api/v1/emergencies/transcribe/` and `/api/v1/emergencies/reports/` pass transcribed Egyptian text to Mariam's classifier.

---

## 4. Files in This Folder

- `egyptian_asr_benchmark_and_finetune.ipynb`: Colab GPU notebook for benchmarking and LoRA fine-tuning.
- `egyptian_asr_benchmark_results.csv`: Benchmark metrics table for all 5 tested models.
- `arabic_metrics.py`: Arabic text normalizer (`normalize_arabic_text`) plus `compute_wer`, `compute_cer`, and `evaluate_predictions`.
- `test_arabic_metrics.py`: Unit tests for `arabic_metrics.py` (`python -m unittest discover -v`).
- `sample_emergency_manifest.csv`: 10-row Egyptian Arabic emergency audio manifest template (`audio_path,transcript,category`).
