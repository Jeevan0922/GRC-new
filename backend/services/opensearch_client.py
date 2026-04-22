"""
OpenSearch BM25 client for control retrieval.
Manages a per-framework index with BM25 (default Okapi BM25 in OpenSearch).
Falls back gracefully if OpenSearch is unavailable.
"""
from __future__ import annotations
from typing import List, Dict

CONTROLS_INDEX_PREFIX = "acga_controls_"


def _get_client():
    from opensearchpy import OpenSearch
    from backend.core.config import settings
    return OpenSearch(
        hosts=[settings.OPENSEARCH_URL],
        http_compress=True,
        use_ssl=False,
        verify_certs=False,
        timeout=5,
    )


def _index_name(framework: str) -> str:
    return f"{CONTROLS_INDEX_PREFIX}{framework.lower()}"


def ensure_index(framework: str):
    """Create the BM25 index for a framework if it doesn't exist."""
    client = _get_client()
    name   = _index_name(framework)
    if client.indices.exists(index=name):
        return
    client.indices.create(
        index=name,
        body={
            "settings": {
                "index": {
                    "similarity": {
                        "default": {"type": "BM25", "b": 0.75, "k1": 1.2}
                    }
                }
            },
            "mappings": {
                "properties": {
                    "control_id":   {"type": "keyword"},
                    "framework":    {"type": "keyword"},
                    "title":        {"type": "text"},
                    "description":  {"type": "text"},
                    "section":      {"type": "text"},
                    "category":     {"type": "keyword"},
                    "keywords":     {"type": "text"},
                    "severity_band":{"type": "keyword"},
                    "risk_weight":  {"type": "float"},
                }
            },
        },
    )
    print(f"✅ OpenSearch index created: {name}")


def index_controls(controls: list, framework: str):
    """Bulk-index control documents into OpenSearch."""
    client = _get_client()
    ensure_index(framework)
    name = _index_name(framework)

    body = []
    for c in controls:
        # Support both ORM objects and dicts
        if isinstance(c, dict):
            cid  = c["control_id"]
            data = {
                "control_id":  c["control_id"],
                "framework":   c["framework"],
                "title":       c["title"],
                "description": c.get("description", ""),
                "section":     c.get("section", ""),
                "category":    c.get("category", ""),
                "keywords":    " ".join(c.get("nlp_keywords") or []),
                "severity_band": c.get("severity_band", ""),
                "risk_weight": c.get("risk_weight", 0.5),
            }
        else:
            cid  = c.control_id
            data = {
                "control_id":  c.control_id,
                "framework":   c.framework,
                "title":       c.title,
                "description": c.description or "",
                "section":     c.section or "",
                "category":    c.category or "",
                "keywords":    " ".join(c.nlp_keywords or []),
                "severity_band": c.severity_band or "",
                "risk_weight": c.risk_weight or 0.5,
            }
        body.append({"index": {"_index": name, "_id": cid}})
        body.append(data)
    if body:
        client.bulk(body=body, refresh=True)
        print(f"✅ Indexed {len(controls)} controls into OpenSearch [{framework}]")


def bm25_search(query: str, framework: str, top_k: int = 10) -> List[Dict]:
    """
    BM25 search over control documents.
    Returns list of {control_id, bm25_score} sorted by score descending.
    """
    client = _get_client()
    name   = _index_name(framework)

    resp = client.search(
        index=name,
        body={
            "size": top_k,
            "query": {
                "multi_match": {
                    "query":  query,
                    "fields": ["title^2", "description", "keywords^1.5", "section"],
                    "type":   "best_fields",
                }
            },
            "_source": ["control_id", "risk_weight"],
        },
    )
    results = []
    for hit in resp["hits"]["hits"]:
        results.append({
            "control_id": hit["_source"]["control_id"],
            "bm25_score": float(hit["_score"]),
            "risk_weight": float(hit["_source"].get("risk_weight", 0.5)),
        })
    return results


def is_available() -> bool:
    """Ping OpenSearch — returns False if unreachable."""
    try:
        from backend.core.config import settings
        if not settings.OPENSEARCH_ENABLED:
            return False
        _get_client().ping()
        return True
    except Exception:
        return False
