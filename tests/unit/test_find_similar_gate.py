"""KnowledgeRepository.find_similar — the similarity-threshold gate (no DB needed)."""
from __future__ import annotations

from types import SimpleNamespace

from app.repositories.knowledge_repository import KnowledgeRepository


def _row(**kw):
    base = {
        "id": "k", "question_original": "q", "question_uz": None, "question_uz_cyr": None,
        "question_ru": None, "question_en": None, "answer_uz": "a", "answer_uz_cyr": None,
        "answer_ru": None, "answer_en": None, "category_id": None, "source": "manual",
        "confidence_score": 1.0, "use_count": 0, "is_active": True, "created_at": None,
        "updated_at": None, "created_by": None, "updated_by": None,
    }
    base.update(kw)
    return SimpleNamespace(**base)


class _Result:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return self._rows


class _FakeSession:
    """execute() is called twice: SET LOCAL ef_search, then the select."""

    def __init__(self, rows):
        self._rows = rows

    async def execute(self, *a, **k):
        return _Result(self._rows)


async def test_threshold_boundary_keeps_and_drops():
    # distances → similarities: 0.10→0.90, 0.18→0.82 (== threshold), 0.30→0.70
    rows = [(_row(id="a"), 0.10), (_row(id="b"), 0.18), (_row(id="c"), 0.30)]
    repo = KnowledgeRepository(_FakeSession(rows))
    hits = await repo.find_similar(embedding=[0.0] * 1536, threshold=0.82, limit=5)
    assert [h["id"] for h in hits] == ["a", "b"]  # 0.70 dropped, 0.82 kept at the boundary
    assert all("similarity" in h for h in hits)
    assert abs(hits[1]["similarity"] - 0.82) < 1e-9


async def test_empty_when_all_below_threshold():
    rows = [(_row(id="a"), 0.50), (_row(id="b"), 0.40)]  # sims 0.50, 0.60
    repo = KnowledgeRepository(_FakeSession(rows))
    hits = await repo.find_similar(embedding=[0.0] * 1536, threshold=0.82, limit=5)
    assert hits == []
