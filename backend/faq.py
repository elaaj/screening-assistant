"""English FAQ retrieval using a single MiniLM embedding per entry."""

import json
import os
import re
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from backend.logging_config import logger

_model: SentenceTransformer | None = None
_embeddings: np.ndarray | None = None
_faq_index: list[dict] = []

FAQ_SIMILARITY_THRESHOLD = float(os.getenv("FAQ_SIMILARITY_THRESHOLD", "0.65"))
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def initialize(faq_path: str | None = None) -> None:
    """Load the English FAQ corpus and compute its embeddings once."""
    global _model, _embeddings, _faq_index

    if _model is not None and _embeddings is not None:
        logger.debug("FAQ knowledge base already initialized; reusing embeddings")
        return

    if faq_path is None:
        faq_path = str(Path(__file__).resolve().parent.parent / "data" / "faq.json")

    logger.info("Loading FAQ embedding model: {}", MODEL_NAME)
    _model = SentenceTransformer(MODEL_NAME, device=os.getenv("FAQ_DEVICE", "cpu"))
    with open(faq_path, "r", encoding="utf-8") as file:
        entries = json.load(file)

    _faq_index = entries
    texts = [entry["question"] for entry in entries]
    _embeddings = _model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    logger.info("Loaded {} English FAQs and {} embedding vectors", len(entries), len(_embeddings))


def search(query: str, language: str = "en", threshold: float | None = None) -> dict | None:
    """Return the best English FAQ match, preserving the existing result shape."""
    if _model is None or _embeddings is None:
        logger.warning("FAQ not initialized — skipping search")
        return None
    threshold = FAQ_SIMILARITY_THRESHOLD if threshold is None else threshold

    sentences = [part.strip() for part in re.split(r"[.!?\n]", query) if part.strip()] or [query]
    query_embeddings = _model.encode(sentences, normalize_embeddings=True, show_progress_bar=False)
    scores = np.dot(_embeddings, query_embeddings.T)
    flat_idx = int(np.argmax(scores))
    best_idx = flat_idx // len(sentences)
    best_score = float(scores.flat[flat_idx])
    if best_score < threshold:
        logger.debug("FAQ search: best score {:.3f} below threshold {:.2f}", best_score, threshold)
        return None

    entry = _faq_index[best_idx]
    logger.info("FAQ match: id={} score={:.3f} category={}", entry.get("id", "?"), best_score, entry.get("category", "?"))
    return {
        "answer": entry.get("answer", ""),
        "question": entry.get("question", ""),
        "score": best_score,
        "category": entry.get("category", ""),
        "id": entry.get("id", ""),
    }
