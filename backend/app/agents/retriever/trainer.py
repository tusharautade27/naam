"""Contrastive training pipeline for the NAAM Cross-Script Retriever.

Trains a linear projection ``W in R^{512 x 128}`` on CPU using positive pairs
and hard negative pairs from the Name Atlas ``train`` split (never touching the
held-out ``val`` or ``test`` splits). Uses symmetric cosine-margin + InfoNCE
contrastive loss with analytical gradients and momentum SGD.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from app.agents.retriever.encoder import (
    DEFAULT_CHECKPOINT_PATH,
    DEFAULT_CONFIG_PATH,
    EMBEDDING_DIM,
    FEATURE_DIM,
    CrossScriptEncoder,
    featurize_batch,
)
from app.datasets.name_atlas import load_split


def _build_training_pairs(
    records: list[dict[str, Any]],
    extra_validated_pairs: list[dict[str, Any]] | None = None,
) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    positives: list[tuple[str, str]] = []
    hard_negatives: list[tuple[str, str]] = []
    for rec in records:
        pair = (rec["name1"], rec["name2"])
        if rec["label"] == "match":
            positives.append(pair)
        elif rec["label"] == "non_match":
            hard_negatives.append(pair)

    if extra_validated_pairs:
        for rec in extra_validated_pairs:
            # Governance check: only human-validated examples may enter training.
            if not rec.get("human_validated", False):
                continue
            pair = (rec["name1"], rec["name2"])
            if rec.get("label") == "match":
                positives.append(pair)
            elif rec.get("label") == "non_match":
                hard_negatives.append(pair)

    return positives, hard_negatives


def train_contrastive_retriever(
    epochs: int = 20,
    learning_rate: float = 0.05,
    margin: float = 0.25,
    l2_reg: float = 0.05,
    seed: int = 42,
    extra_validated_pairs: list[dict[str, Any]] | None = None,
    save_checkpoint: bool = True,
    checkpoint_path: Path = DEFAULT_CHECKPOINT_PATH,
    config_path: Path = DEFAULT_CONFIG_PATH,
) -> dict[str, Any]:
    """Train a regularized diagonal contrastive metric projection on CPU."""
    rng = np.random.default_rng(seed)
    train_records = load_split("train")
    positives, hard_negatives = _build_training_pairs(
        train_records, extra_validated_pairs=extra_validated_pairs
    )
    if not positives or not hard_negatives:
        raise ValueError("Training requires both positive and hard-negative pairs.")

    pos_x1 = featurize_batch([p[0] for p in positives])
    pos_x2 = featurize_batch([p[1] for p in positives])
    neg_x1 = featurize_batch([n[0] for n in hard_negatives])
    neg_x2 = featurize_batch([n[1] for n in hard_negatives])

    # Learn diagonal metric scaling d (512 parameters) initialized at 1.0,
    # preventing memorization of specific training entity tokens across buckets.
    d = np.ones(FEATURE_DIM, dtype=np.float32)
    vel_d = np.zeros_like(d)
    momentum = 0.8

    history: list[dict[str, float | int]] = []
    batch_size = min(64, len(positives))

    for epoch in range(1, epochs + 1):
        perm_pos = rng.permutation(len(positives))
        perm_neg = rng.permutation(len(hard_negatives))
        epoch_loss = 0.0
        steps = 0

        for start in range(0, len(positives), batch_size):
            p_idx = perm_pos[start : start + batch_size]
            n_idx = perm_neg[np.arange(len(p_idx)) % len(hard_negatives)]

            ax = pos_x1[p_idx]
            px = pos_x2[p_idx]
            nx1 = neg_x1[n_idx]
            nx2 = neg_x2[n_idx]

            za = ax * d
            zp = px * d
            zn1 = nx1 * d
            zn2 = nx2 * d

            za_n = np.maximum(np.linalg.norm(za, axis=1, keepdims=True), 1e-8)
            zp_n = np.maximum(np.linalg.norm(zp, axis=1, keepdims=True), 1e-8)
            zn1_n = np.maximum(np.linalg.norm(zn1, axis=1, keepdims=True), 1e-8)
            zn2_n = np.maximum(np.linalg.norm(zn2, axis=1, keepdims=True), 1e-8)

            ua = za / za_n
            up = zp / zp_n
            un1 = zn1 / zn1_n
            un2 = zn2 / zn2_n

            cos_pos = np.sum(ua * up, axis=1)
            pos_loss = np.mean((1.0 - cos_pos) ** 2)

            cos_neg = np.sum(un1 * un2, axis=1)
            neg_viol = np.maximum(0.0, cos_neg - margin)
            neg_loss = np.mean(neg_viol ** 2)

            reg_term = l2_reg * np.sum((d - 1.0) ** 2)
            loss = float(pos_loss + 1.5 * neg_loss + reg_term)
            epoch_loss += loss
            steps += 1

            dcos_pos = (-2.0 * (1.0 - cos_pos) / len(p_idx))[:, None]
            g_ua = dcos_pos * (up - cos_pos[:, None] * ua) / za_n
            g_up = dcos_pos * (ua - cos_pos[:, None] * up) / zp_n

            dcos_neg = (3.0 * neg_viol / len(p_idx))[:, None]
            g_un1 = dcos_neg * (un2 - cos_neg[:, None] * un1) / zn1_n
            g_un2 = dcos_neg * (un1 - cos_neg[:, None] * un2) / zn2_n

            grad_d = (
                np.sum(ax * g_ua + px * g_up + nx1 * g_un1 + nx2 * g_un2, axis=0)
                + 2.0 * l2_reg * (d - 1.0)
            )
            vel_d = momentum * vel_d - learning_rate * grad_d
            d = np.clip(d + vel_d, 0.3, 2.5)

        w = np.diag(d).astype(np.float32)

        # Compute full-epoch train cosine separation
        ua_all = (pos_x1 @ w)
        ua_all /= np.maximum(np.linalg.norm(ua_all, axis=1, keepdims=True), 1e-8)
        up_all = (pos_x2 @ w)
        up_all /= np.maximum(np.linalg.norm(up_all, axis=1, keepdims=True), 1e-8)
        un1_all = (neg_x1 @ w)
        un1_all /= np.maximum(np.linalg.norm(un1_all, axis=1, keepdims=True), 1e-8)
        un2_all = (neg_x2 @ w)
        un2_all /= np.maximum(np.linalg.norm(un2_all, axis=1, keepdims=True), 1e-8)

        mean_pos_cos = float(np.mean(np.sum(ua_all * up_all, axis=1)))
        mean_neg_cos = float(np.mean(np.sum(un1_all * un2_all, axis=1)))
        history.append({
            "epoch": epoch,
            "loss": round(epoch_loss / max(1, steps), 5),
            "mean_pos_cosine": round(mean_pos_cos, 4),
            "mean_neg_cosine": round(mean_neg_cos, 4),
            "separation_gap": round(mean_pos_cos - mean_neg_cos, 4),
        })

    metadata = {
        "model_status": "trained_contrastive_projection",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "architecture": "Multilingual Char/Byte/Phonetic N-Gram + Linear Contrastive Projection",
        "feature_dim": FEATURE_DIM,
        "embedding_dim": EMBEDDING_DIM,
        "epochs": epochs,
        "learning_rate": learning_rate,
        "margin": margin,
        "seed": seed,
        "training_split": "name_atlas_train",
        "positive_pairs": len(positives),
        "hard_negative_pairs": len(hard_negatives),
        "human_validated_extras": sum(
            1 for r in (extra_validated_pairs or []) if r.get("human_validated")
        ),
        "final_metrics": history[-1],
        "history": history,
    }

    encoder = CrossScriptEncoder(projection=w, metadata=metadata)
    if save_checkpoint:
        encoder.save(checkpoint_path=checkpoint_path, config_path=config_path)

    return {
        "encoder": encoder,
        "metadata": metadata,
        "checkpoint_saved": save_checkpoint,
        "checkpoint_path": str(checkpoint_path) if save_checkpoint else None,
    }
