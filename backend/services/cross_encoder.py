"""
Cross-Encoder Reranking
────────────────────────
After BM25 + FAISS hybrid retrieval (RRF), a cross-encoder scores each
(query, control_text) pair jointly — giving much more accurate relevance
scores than bi-encoder cosine similarity alone.

Model: cross-encoder/ms-marco-MiniLM-L-6-v2  (fast, ~80MB)
Falls back gracefully if model unavailable.
"""
from __future__ import annotations
from typing import List

_cross_encoder = None


def _get_cross_encoder():
    global _cross_encoder
    if _cross_encoder is None:
        from sentence_transformers import CrossEncoder
        _cross_encoder = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2", max_length=512)
        print("Cross-encoder loaded: cross-encoder/ms-marco-MiniLM-L-6-v2")
    return _cross_encoder


def rerank(query: str, candidates: List[dict], top_k: int = None) -> List[dict]:
    """
    Rerank retrieval candidates using a cross-encoder.

    Args:
        query:      The policy text query (first 512 chars used).
        candidates: List of dicts with keys: control, top_score, top_chunk, ...
                    Each candidate must have a 'control' object with .title and .description.
        top_k:      If set, return only top_k results. Otherwise return all reranked.

    Returns:
        Same list reordered by cross-encoder score, with 'cross_encoder_score' added.
    """
    if not candidates:
        return candidates

    try:
        ce = _get_cross_encoder()

        # Build (query, passage) pairs
        # passage = control title + description + top matched chunk
        pairs = []
        for c in candidates:
            ctrl    = c["control"]
            title   = ctrl["title"] if isinstance(ctrl, dict) else ctrl.title
            desc    = ctrl.get("description", "") if isinstance(ctrl, dict) else (ctrl.description or "")
            passage = f"{title}. {desc}. {c.get('top_chunk', '')}"
            pairs.append((query[:512], passage[:512]))

        scores = ce.predict(pairs)

        for i, c in enumerate(candidates):
            c["cross_encoder_score"] = round(float(scores[i]), 4)

        candidates.sort(key=lambda x: x["cross_encoder_score"], reverse=True)

        if top_k:
            return candidates[:top_k]
        return candidates

    except Exception as e:
        print(f"Cross-encoder reranking skipped: {e}")
        # Return original order with a placeholder score
        for c in candidates:
            c.setdefault("cross_encoder_score", None)
        return candidates


def is_available() -> bool:
    try:
        _get_cross_encoder()
        return True
    except Exception:
        return False
