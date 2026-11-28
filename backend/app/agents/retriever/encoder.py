"""Byte/character n-gram + cross-script romanization multilingual encoder.

Maps names in any of the six supported scripts (Latin, Devanagari, Tamil,
Arabic, Cyrillic, Han) into a fixed 512-dim sparse-hashed feature vector,
and optionally applies a contrastively trained linear projection matrix
``W in R^{512 x 128}`` to produce unit-norm 128-dim retrieval embeddings.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np

from app.matching.name_matcher import normalize_name
from app.matching.six_script import fold_mixed_confusables, phonetic_skeleton, romanize_name

FEATURE_DIM = 512
EMBEDDING_DIM = 512
REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_CHECKPOINT_PATH = REPO_ROOT / "models" / "checkpoints" / "naam_retriever.npz"
DEFAULT_CONFIG_PATH = REPO_ROOT / "models" / "configs" / "retriever_config.json"


def _stable_bucket(token: str, dim: int = FEATURE_DIM) -> tuple[int, float]:
    digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
    val = int.from_bytes(digest, "little")
    idx = val % dim
    sign = 1.0 if ((val >> 63) & 1) == 0 else -1.0
    return idx, sign


def featurize_name(name: str) -> np.ndarray:
    """Compute a 512-dim L2-normalized multi-script char/byte/phonetic feature vector."""
    vec = np.zeros(FEATURE_DIM, dtype=np.float32)
    folded, _ = fold_mixed_confusables(name)
    norm = normalize_name(folded)
    if not norm:
        return vec

    rom = romanize_name(name)
    rom_full = rom["romanized_full"] or norm
    skel = phonetic_skeleton(rom_full)

    # 1. Raw normalized character n-grams (captures same-script morphology)
    padded_raw = f"^{norm}$"
    for n in (2, 3, 4):
        for i in range(max(0, len(padded_raw) - n + 1)):
            gram = f"raw:{n}:{padded_raw[i:i+n]}"
            idx, sign = _stable_bucket(gram)
            vec[idx] += sign * 0.5

    # 2. Cross-script romanized n-grams (primary cross-script bridge across 6 scripts)
    # Include both spaced primary romanization and compact/smoothed candidates per token
    rom_forms = [rom_full]
    for tok_info in rom["tokens"]:
        for cand in tok_info.get("candidates", [])[:3]:
            if cand and cand not in rom_forms:
                rom_forms.append(cand)
    # Also add full joined string without spaces for Han multi-char names
    compact_rom = "".join(rom_full.split())
    if compact_rom and compact_rom not in rom_forms:
        rom_forms.append(compact_rom)

    for r_idx, r_form in enumerate(rom_forms[:4]):
        weight = 1.0 if r_idx == 0 else 0.55
        padded_rom = f"^{r_form}$"
        for n in (2, 3, 4):
            for i in range(max(0, len(padded_rom) - n + 1)):
                gram = f"rom:{n}:{padded_rom[i:i+n]}"
                idx, sign = _stable_bucket(gram)
                vec[idx] += sign * weight

    # 3. Order-invariant token & phonetic skeleton features
    for tok in rom_full.split():
        idx, sign = _stable_bucket(f"tok:{tok}")
        vec[idx] += sign * 1.4
        # Initial letter feature (helps partial/initial expansion retrieval)
        idx_i, sign_i = _stable_bucket(f"init:{tok[0]}")
        vec[idx_i] += sign_i * 0.4

    for sk_tok in skel.split():
        idx, sign = _stable_bucket(f"skel:{sk_tok}")
        vec[idx] += sign * 1.1
        for i in range(max(0, len(sk_tok) - 1)):
            idx_bg, sign_bg = _stable_bucket(f"sk2:{sk_tok[i:i+2]}")
            vec[idx_bg] += sign_bg * 0.6

    # 4. UTF-8 byte bigrams for script-agnostic fallback robustness
    raw_bytes = norm.encode("utf-8")
    for i in range(max(0, len(raw_bytes) - 1)):
        bgram = f"b:{raw_bytes[i]}:{raw_bytes[i+1]}"
        idx, sign = _stable_bucket(bgram)
        vec[idx] += sign * 0.25

    norm_val = float(np.linalg.norm(vec))
    if norm_val > 1e-8:
        vec /= norm_val
    return vec


def featurize_batch(names: list[str]) -> np.ndarray:
    """Featurize a list of names into a (N, 512) float32 matrix."""
    if not names:
        return np.zeros((0, FEATURE_DIM), dtype=np.float32)
    return np.vstack([featurize_name(n) for n in names]).astype(np.float32)


class CrossScriptEncoder:
    """Multilingual name encoder with optional contrastively learned projection."""

    def __init__(
        self,
        projection: np.ndarray | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.projection = projection  # shape (512, 128) when trained
        self.metadata = metadata or {
            "model_status": "untrained_char_ngram_baseline",
            "feature_dim": FEATURE_DIM,
            "embedding_dim": FEATURE_DIM,
        }

    @property
    def is_trained(self) -> bool:
        return self.projection is not None

    @property
    def dim(self) -> int:
        return int(self.projection.shape[1]) if self.projection is not None else FEATURE_DIM

    def encode(self, names: list[str]) -> np.ndarray:
        """Encode names into L2-normalized float32 embeddings."""
        feats = featurize_batch(names)
        if feats.shape[0] == 0:
            return np.zeros((0, self.dim), dtype=np.float32)
        if self.projection is not None:
            emb = feats @ self.projection
        else:
            emb = feats
        norms = np.linalg.norm(emb, axis=1, keepdims=True)
        norms = np.maximum(norms, 1e-8)
        return (emb / norms).astype(np.float32)

    def encode_one(self, name: str) -> np.ndarray:
        return self.encode([name])[0]

    def cosine_similarity(self, name1: str, name2: str) -> float:
        embs = self.encode([name1, name2])
        return float(np.clip(np.dot(embs[0], embs[1]), -1.0, 1.0))

    def save(
        self,
        checkpoint_path: Path = DEFAULT_CHECKPOINT_PATH,
        config_path: Path = DEFAULT_CONFIG_PATH,
    ) -> None:
        checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.parent.mkdir(parents=True, exist_ok=True)
        if self.projection is None:
            raise ValueError("Cannot save checkpoint for an untrained encoder.")
        np.savez_compressed(checkpoint_path, projection=self.projection)
        with config_path.open("w", encoding="utf-8") as fh:
            json.dump(self.metadata, fh, indent=2)

    @classmethod
    def load(
        cls,
        checkpoint_path: Path = DEFAULT_CHECKPOINT_PATH,
        config_path: Path = DEFAULT_CONFIG_PATH,
    ) -> "CrossScriptEncoder":
        if not checkpoint_path.exists():
            return cls(projection=None)
        data = np.load(checkpoint_path)
        proj = data["projection"].astype(np.float32)
        metadata: dict[str, Any] = {
            "model_status": "trained_contrastive_projection",
            "checkpoint_path": str(checkpoint_path),
        }
        if config_path.exists():
            with config_path.open("r", encoding="utf-8") as fh:
                metadata = json.load(fh)
        return cls(projection=proj, metadata=metadata)
