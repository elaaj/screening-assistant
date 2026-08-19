"""English FAQ corpus and retrieval tests with a deterministic model double."""

import json
from pathlib import Path

import numpy as np
import pytest

from backend import faq


class FakeSentenceTransformer:
    calls = 0

    def __init__(self, name, device="cpu"):
        assert name == "sentence-transformers/all-MiniLM-L6-v2"
        FakeSentenceTransformer.calls += 1

    def encode(self, texts, normalize_embeddings=True, show_progress_bar=False):
        if isinstance(texts, str):
            texts = [texts]
        output = np.zeros((len(texts), 384), dtype=float)
        for row, text in enumerate(texts):
            for word in text.lower().split():
                output[row, hash(word) % 384] += 1
        norms = np.linalg.norm(output, axis=1, keepdims=True)
        return output / np.where(norms == 0, 1, norms)


@pytest.fixture
def fake_faq(monkeypatch):
    faq._model = None
    faq._embeddings = None
    faq._faq_index = []
    FakeSentenceTransformer.calls = 0
    monkeypatch.setattr(faq, "SentenceTransformer", FakeSentenceTransformer)
    faq.initialize()
    yield
    faq._model = None
    faq._embeddings = None
    faq._faq_index = []


def test_corpus_has_48_single_language_entries_and_embeds_once(fake_faq):
    entries = json.loads(Path("data/faq.json").read_text())
    assert len(entries) == 48
    assert all(set(entry) == {"id", "category", "question", "answer"} for entry in entries)
    assert faq._embeddings.shape == (48, 384)
    faq.initialize()
    assert FakeSentenceTransformer.calls == 1


def test_retrieves_field_service_answers_and_shape(fake_faq):
    result = faq.search("What does the technician role pay?")
    assert result["id"] == "pay_01"
    assert result["category"] == "compensation"
    assert result["score"] >= 0.65
    assert "answer" in result and "question" in result
    assert "AsterVale" not in result["answer"] or "pay" in result["answer"]


def test_retrieves_training_and_rejects_irrelevant_statement(fake_faq):
    assert faq.search("Is technical training provided?")["category"] == "training"
    assert faq.search("My name is Elliot Morgan and I live in Manchester") is None
    assert faq.search("What does the role pay?", threshold=.99) is None
