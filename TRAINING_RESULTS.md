# BERT Training Results — 515K Hotel Reviews (2026-10-20)

## Setup
- **Dataset:** Dricz/515k-Hotel-Reviews-In-Europe (HuggingFace)
- **Reviews used:** 491,150 (515,738 total − empty/short after cleaning)
- **Split:** 442,035 train / 49,115 test (90/10, seed 42)
- **Model:** bert-base-uncased, sequence classification (2 labels)
- **Labels:** Reviewer_Score >= 7 → positive (1), else negative (0)
- **Training:** 3 epochs, batch 16/32, fp16, max_length 256, T4 GPU (Colab)
- **Time:** ~2h 55m (82,884 steps)

## Results
| Epoch | Train Loss | Val Loss | Accuracy |
|-------|-----------|----------|----------|
| 1 | 0.454 | 0.457 | 82.94% |
| 2 | 0.453 | 0.473 | 82.94% |
| 3 | 0.267 | 0.299 | **87.37%** |

- **Final eval accuracy: 0.8737** · eval loss: 0.2987
- Model: `bert-hotel-515k-final` (439 MB) on Google Drive.

## Notes
- Binary sentiment classifier — NOT aspect-level ABSA (aspects come from the
  Booking-com ABSA model).
- Notebook: `colab/10_global_bert_training.ipynb`
  (fix applied: Trainer arg `tokenizer` → `processing_class` for new
  transformers versions).
