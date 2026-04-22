"""
Hybrid Retrieval — BM25 (OpenSearch) + Dense (FAISS) via Reciprocal Rank Fusion (RRF),
followed by Cross-Encoder reranking.

Pipeline:
  1. FAISS dense retrieval  (bi-encoder cosine similarity)
  2. BM25 retrieval         (OpenSearch, optional)
  3. RRF fusion             (merge ranked lists)
  4. Cross-encoder rerank   (joint query-passage scoring, optional)
"""
from __future__ import annotations
from typing import List, Dict
from sqlalchemy.orm import Session

RRF_K = 60   # standard RRF constant


def _rrf_score(rank: int) -> float:
    return 1.0 / (RRF_K + rank + 1)


def hybrid_search(
    policy_chunks: List[str],
    framework: str,
    db: Session,
    top_k: int = 3,
) -> List[dict]:
    """
    Hybrid retrieval combining BM25 + FAISS dense search via RRF.
    Returns same format as search_policy_against_controls:
      [{control, top_score, top_chunk, retrieval_method}]
    Falls back to FAISS-only if OpenSearch is unavailable.
    """
    from backend.services.opensearch_client import bm25_search, is_available
    from backend.services.faiss_index import search_policy_against_controls, get_control_index
    from backend.models.controls import Control

    # ── Always run FAISS dense retrieval ─────────────────────────────────────
    faiss_results = search_policy_against_controls(policy_chunks, framework, db)
    # faiss_results: [{control, top_score, top_chunk}]

    if not is_available():
        for r in faiss_results:
            r["retrieval_method"] = "dense_only"
        # Still apply cross-encoder reranking on FAISS-only results
        from backend.services.cross_encoder import rerank
        query = " ".join(policy_chunks)[:512]
        return rerank(query, faiss_results)

    # ── BM25 retrieval — query = concatenated policy chunks (first 1000 chars) ─
    query       = " ".join(policy_chunks)[:1000]
    bm25_hits   = bm25_search(query, framework, top_k=len(faiss_results))
    # bm25_hits: [{control_id, bm25_score}]

    # ── Build rank maps ───────────────────────────────────────────────────────
    # FAISS rank map: control_id → (rank, top_score, top_chunk, control_dict)
    faiss_rank_map: dict = {}
    for rank, item in enumerate(faiss_results):
        cid = item["control"]["control_id"]
        faiss_rank_map[cid] = {
            "rank":      rank,
            "top_score": item["top_score"],
            "top_chunk": item["top_chunk"],
            "control":   item["control"],
        }

    # BM25 rank map: control_id → rank
    bm25_rank_map: dict = {h["control_id"]: rank for rank, h in enumerate(bm25_hits)}

    # ── Compute RRF scores for all controls seen in either list ───────────────
    all_control_ids = set(faiss_rank_map.keys()) | set(bm25_rank_map.keys())
    rrf_scores: dict = {}
    for cid in all_control_ids:
        score = 0.0
        if cid in faiss_rank_map:
            score += _rrf_score(faiss_rank_map[cid]["rank"])
        if cid in bm25_rank_map:
            score += _rrf_score(bm25_rank_map[cid])
        rrf_scores[cid] = score

    # ── Sort by RRF score, resolve control objects ────────────────────────────
    sorted_ids = sorted(rrf_scores, key=lambda c: rrf_scores[c], reverse=True)

    # Pre-fetch any controls that appeared in BM25 but not FAISS
    bm25_only_ids = set(bm25_rank_map.keys()) - set(faiss_rank_map.keys())
    bm25_only_controls: dict = {}
    if bm25_only_ids:
        from backend.services.faiss_index import _control_to_dict
        rows = db.query(Control).filter(
            Control.control_id.in_(bm25_only_ids),
            Control.framework == framework.upper(),
        ).all()
        bm25_only_controls = {c.control_id: _control_to_dict(c) for c in rows}

    merged = []
    for cid in sorted_ids:
        if cid in faiss_rank_map:
            entry = faiss_rank_map[cid]
            merged.append({
                "control":          entry["control"],
                "top_score":        entry["top_score"],
                "top_chunk":        entry["top_chunk"],
                "rrf_score":        round(rrf_scores[cid], 6),
                "retrieval_method": "hybrid_bm25_dense",
            })
        elif cid in bm25_only_controls:
            merged.append({
                "control":          bm25_only_controls[cid],
                "top_score":        0.0,
                "top_chunk":        policy_chunks[0][:300] if policy_chunks else "",
                "rrf_score":        round(rrf_scores[cid], 6),
                "retrieval_method": "bm25_only",
            })

    # ── Cross-encoder reranking (final step) ──────────────────────────────────
    from backend.services.cross_encoder import rerank
    query = " ".join(policy_chunks)[:512]
    merged = rerank(query, merged)
    for r in merged:
        r["retrieval_method"] = "hybrid_bm25_dense_reranked"

    return merged
