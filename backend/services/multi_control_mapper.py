"""
Multi-control mapping: given an evidence document embedding,
find all controls it satisfies above a similarity threshold.
Uses the persistent FAISS control index.
"""
import numpy as np
from typing import List
from sqlalchemy.orm import Session
from backend.models.controls import Control
from backend.services.faiss_index import get_control_index

MAPPING_THRESHOLD = 0.55   # cosine similarity to consider evidence relevant to a control


def find_mapped_controls(
    evidence_embedding: list,
    primary_control_id: str,
    framework: str,
    db: Session,
    top_k: int = 5,
) -> List[dict]:
    """
    Given an evidence embedding, find other controls in the same framework
    that this evidence likely satisfies (above MAPPING_THRESHOLD).
    Excludes the primary control.
    """
    try:
        index, controls, control_embeddings = get_control_index(db, framework)

        query = np.array(evidence_embedding, dtype=np.float32).reshape(1, -1)
        k = min(top_k + 1, len(controls))  # +1 to account for excluding primary
        scores, indices = index.search(query, k=k)

        mapped = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(controls):
                continue
            control = controls[idx]
            if control["control_id"] == primary_control_id.upper():
                continue
            if float(score) >= MAPPING_THRESHOLD:
                mapped.append({
                    "control_id":   control["control_id"],
                    "title":        control["title"],
                    "framework":    control["framework"],
                    "similarity":   round(float(score), 3),
                    "severity_band": control["severity_band"],
                })

        return mapped[:top_k]
    except Exception:
        return []
