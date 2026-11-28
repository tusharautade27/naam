"""FAISS-backed Top-K Cross-Script Retriever and retrieval evaluation."""

from __future__ import annotations

import time
from typing import Any

import numpy as np

from app.agents.retriever.encoder import CrossScriptEncoder
from app.datasets.name_atlas import load_entity_gallery, load_split
from app.matching.six_script import detect_script_six

try:
    import faiss  # type: ignore
    _HAS_FAISS = True
except ImportError:  # pragma: no cover
    faiss = None
    _HAS_FAISS = False


class VectorRetrieverIndex:
    """FAISS IndexFlatIP (cosine similarity) index with NumPy CPU fallback."""

    def __init__(
        self,
        records: list[dict[str, Any]],
        encoder: CrossScriptEncoder | None = None,
    ) -> None:
        self.encoder = encoder or CrossScriptEncoder.load()
        self.records = list(records)
        names = [r["name"] for r in self.records]
        self.embeddings = self.encoder.encode(names)
        self.backend = "faiss_IndexFlatIP" if _HAS_FAISS else "numpy_cosine_fallback"

        if _HAS_FAISS and len(self.records) > 0:
            self._index = faiss.IndexFlatIP(self.encoder.dim)
            self._index.add(np.ascontiguousarray(self.embeddings, dtype=np.float32))
        else:
            self._index = None

    def search(self, query: str, top_k: int = 10) -> tuple[list[dict[str, Any]], float]:
        """Return Top-K retrieved records with cosine scores and latency in ms."""
        t0 = time.perf_counter()
        if not self.records:
            return [], 0.0

        k = min(top_k, len(self.records))
        q_emb = self.encoder.encode([query])

        if self._index is not None:
            scores, indices = self._index.search(
                np.ascontiguousarray(q_emb, dtype=np.float32), k
            )
            scores_row = scores[0]
            indices_row = indices[0]
        else:
            sims = (self.embeddings @ q_emb[0]).astype(np.float32)
            indices_row = np.argsort(-sims)[:k]
            scores_row = sims[indices_row]

        results: list[dict[str, Any]] = []
        for rank, (idx, score) in enumerate(zip(indices_row, scores_row), start=1):
            if int(idx) < 0:
                continue
            rec = dict(self.records[int(idx)])
            rec["rank"] = rank
            rec["retrieval_score"] = round(float(np.clip(score, 0.0, 1.0)), 4)
            rec["retrieval_percent"] = round(float(np.clip(score, 0.0, 1.0)) * 100)
            results.append(rec)

        latency_ms = (time.perf_counter() - t0) * 1000.0
        return results, latency_ms


def evaluate_retriever(
    split: str = "test",
    encoder: CrossScriptEncoder | None = None,
    top_k: int = 10,
) -> dict[str, Any]:
    """Evaluate Recall@1, Recall@5, Recall@10, MRR, and P95 latency on Name Atlas."""
    enc = encoder or CrossScriptEncoder.load()
    gallery_entities = load_entity_gallery()

    # Build a gallery containing the canonical Latin record for every entity
    gallery_records = [
        {
            "entity_id": g["entity_id"],
            "name": g["canonical_latin"],
            "script": "Latin",
            "origin_group": g["origin_group"],
        }
        for g in gallery_entities
    ]
    index = VectorRetrieverIndex(gallery_records, encoder=enc)

    # Queries are positive cross-script / variant names from the requested split
    split_records = load_split(split)
    queries = [
        r for r in split_records
        if r["label"] == "match" and r["entity_id_1"] == r["entity_id_2"]
    ]

    r1 = 0
    r5 = 0
    r10 = 0
    mrr_sum = 0.0
    latencies: list[float] = []
    by_script: dict[str, dict[str, int]] = {}

    for item in queries:
        # Query with the non-canonical / cross-script form (name2) to retrieve entity_id_1
        q_name = item["name2"]
        q_script = detect_script_six(q_name)
        target_id = item["entity_id_1"]

        hits, lat = index.search(q_name, top_k=top_k)
        latencies.append(lat)

        hit_ids = [h["entity_id"] for h in hits]
        rank = hit_ids.index(target_id) + 1 if target_id in hit_ids else None

        bucket = by_script.setdefault(q_script, {"total": 0, "r1": 0, "r5": 0, "r10": 0})
        bucket["total"] += 1

        if rank is not None:
            mrr_sum += 1.0 / rank
            if rank <= 1:
                r1 += 1
                bucket["r1"] += 1
            if rank <= 5:
                r5 += 1
                bucket["r5"] += 1
            if rank <= 10:
                r10 += 1
                bucket["r10"] += 1

    total = len(queries)
    p95_ms = float(np.percentile(latencies, 95)) if latencies else 0.0
    mean_ms = float(np.mean(latencies)) if latencies else 0.0

    by_script_summary = {
        sc: {
            "total": v["total"],
            "recall_at_1": round(v["r1"] / v["total"], 4) if v["total"] else 0.0,
            "recall_at_5": round(v["r5"] / v["total"], 4) if v["total"] else 0.0,
            "recall_at_10": round(v["r10"] / v["total"], 4) if v["total"] else 0.0,
        }
        for sc, v in sorted(by_script.items())
    }

    return {
        "split": split,
        "gallery_size": len(gallery_records),
        "query_count": total,
        "index_backend": index.backend,
        "model_status": enc.metadata.get("model_status", "unknown"),
        "recall_at_1": round(r1 / total, 4) if total else 0.0,
        "recall_at_5": round(r5 / total, 4) if total else 0.0,
        "recall_at_10": round(r10 / total, 4) if total else 0.0,
        "mrr": round(mrr_sum / total, 4) if total else 0.0,
        "mean_latency_ms": round(mean_ms, 3),
        "p95_latency_ms": round(p95_ms, 3),
        "by_query_script": by_script_summary,
    }
