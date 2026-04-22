"""
Chat with Evidence
──────────────────
Given a user question and an org's uploaded evidence:
  1. Embed the question
  2. Find the most relevant evidence records via cosine similarity on stored embeddings
  3. Extract text chunks from those evidence records (stored ai_reasoning + what_missing as proxy)
  4. Build a grounded prompt with conversation history
  5. Call Ollama llama3.2 and return the answer + source filenames
"""

import json
import numpy as np
import ollama

MODEL        = "llama3.2"
TOP_K        = 5      # max evidence records to include as context
MAX_HISTORY  = 6      # last N messages to include in conversation history


def _cosine_similarity(a: list, b: list) -> float:
    va, vb = np.array(a, dtype=np.float32), np.array(b, dtype=np.float32)
    denom = np.linalg.norm(va) * np.linalg.norm(vb)
    return float(np.dot(va, vb) / denom) if denom > 0 else 0.0


def _retrieve_relevant_evidence(question_embedding: list, evidence_records: list, top_k: int = TOP_K) -> list:
    """Rank evidence records by cosine similarity to the question embedding."""
    scored = []
    for e in evidence_records:
        if not e.embedding:
            continue
        sim = _cosine_similarity(question_embedding, e.embedding)
        scored.append((sim, e))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [e for _, e in scored[:top_k]]


def _build_evidence_context(records: list) -> tuple[str, list]:
    """Build a context string from evidence records. Returns (context_text, source_filenames)."""
    parts    = []
    sources  = []
    for e in records:
        sources.append(e.filename)
        chunk = (
            f"[Evidence: {e.filename} | Control: {e.control_id} | "
            f"Verdict: {e.sufficiency_verdict}]\n"
            f"{e.ai_reasoning or ''}"
        )
        if e.what_missing:
            chunk += f"\nGaps identified: {e.what_missing}"
        if e.recommendations:
            chunk += f"\nRecommendations: {e.recommendations}"
        parts.append(chunk)
    return "\n\n---\n\n".join(parts), sources


def answer_question(
    question: str,
    evidence_records: list,
    history: list,          # list of {"role": "user"|"assistant", "content": str}
    control_id: str = None,
    framework: str = "DPDP",
) -> dict:
    """
    Answer a compliance question grounded in the org's uploaded evidence.
    Returns {"answer": str, "sources": list[str], "grounded": bool}
    """
    from backend.services.rag_pipeline import get_embedding

    question_embedding = get_embedding(question)
    relevant           = _retrieve_relevant_evidence(question_embedding, evidence_records)

    if not relevant:
        return {
            "answer":   "No relevant evidence found in the vault. Please upload evidence documents first.",
            "sources":  [],
            "grounded": False,
        }

    context, sources = _build_evidence_context(relevant)

    scope = f"control {control_id}" if control_id else f"{framework} framework"

    system_prompt = (
        f"You are a compliance analyst assistant for the {framework} framework. "
        f"Answer questions strictly based on the evidence documents provided. "
        f"If the evidence does not contain enough information to answer, say so clearly. "
        f"Do not make up facts. Be concise and precise."
    )

    messages = [{"role": "system", "content": system_prompt}]

    # Add conversation history (last MAX_HISTORY messages)
    for msg in history[-MAX_HISTORY:]:
        messages.append({"role": msg["role"], "content": msg["content"]})

    # Add current question with evidence context
    user_content = (
        f"Based on the following evidence for {scope}, answer this question:\n\n"
        f"Question: {question}\n\n"
        f"Evidence Context:\n{context}"
    )
    messages.append({"role": "user", "content": user_content})

    try:
        response = ollama.chat(
            model=MODEL,
            messages=messages,
            options={"temperature": 0.1, "num_predict": 500},
        )
        answer = response["message"]["content"].strip()
        return {"answer": answer, "sources": sources, "grounded": True}
    except Exception as e:
        return {
            "answer":   f"LLM unavailable: {str(e)}. Please ensure Ollama is running with llama3.2.",
            "sources":  sources,
            "grounded": False,
        }
