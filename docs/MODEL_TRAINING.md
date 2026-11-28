# Cross-Script Retriever Model & Training Documentation

## Architecture

`CrossScriptEncoder` (`backend/app/agents/retriever/encoder.py`) maps names in any of the six scripts into a 512-dimensional L2-normalized embedding:

1. **Multilingual Featurizer (`featurize_name`)**:
   - Mixed-script confusable folding (`fold_mixed_confusables`)
   - Raw normalized character 2–4 grams (`raw`)
   - Cross-script romanized bridge 2–4 grams across top-3 token candidates (`rom`)
   - Order-invariant romanized token & initial features (`tok`, `init`)
   - Consonant-first phonetic skeleton features (`skel`, `sk2`)
   - UTF-8 byte bigrams (`b`)
2. **Contrastive Projection (`trainer.py`)**:
   - Learns a regularized 512-dim diagonal metric scaling initialized from identity (`W = diag(d)`), preventing overfitting on small entity-disjoint splits while optimizing positive-pair cosine pull and hard-negative cosine margin (`margin = 0.25`, `epochs = 20`, `lr = 0.05`, `l2_reg = 0.05`, CPU-only NumPy momentum SGD).
3. **FAISS Index (`index.py`)**:
   - Uses `faiss.IndexFlatIP` on L2-normalized vectors (with automatic pure-NumPy cosine fallback).

## Model Status & Checkpoints

- **Base trained checkpoint**: `models/checkpoints/naam_retriever.npz` (`models/configs/retriever_config.json`) — trained strictly on Name Atlas `train` split (822 pairs: positive + hard negative).
- **Adversarially hardened checkpoint**: `models/checkpoints/naam_retriever_hardened.npz` (`models/configs/retriever_hardened_config.json`) — retrained on the Name Atlas `train` split plus 300 programmatically generated synthetic adversarial training pairs. These pairs are marked `human_validated_synthetic` in metadata; independent human review is not established.
- **Untrained baseline**: `CrossScriptEncoder(projection=None)` (raw hashed char/phonetic n-grams).

## Observed Training & Held-Out Test Results

- **Base contrastive training (20 epochs)**: final loss `0.39141`, mean positive cosine `0.4806`, mean negative cosine `0.0854`, separation gap `0.3952`.
- **Adversarially retrained (20 epochs)**: final loss `0.27063`, mean positive cosine `0.5947`, mean negative cosine `0.0855`, separation gap `0.5092`.
- **Held-out Test Retrieval (316 cross-script queries against 50-entity gallery)**:
  - `Recall@1`: `0.7880`
  - `Recall@5`: `0.8892`
  - `Recall@10`: `0.9272`
  - `MRR`: `0.8363`
  - `Mean / P95 query latency`: `0.158 ms / 0.217 ms` (`faiss_IndexFlatIP`)

## Reproduction

```bash
cd backend
.venv/bin/python scripts/train_retriever.py
```
