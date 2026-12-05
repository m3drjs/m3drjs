"""Learning content, summaries and chat with a (fake) generative model: LLM
output is used when valid, rule-based fallbacks kick in when it is not, and
provider failures surface as clear errors."""
import json

import pytest

from app.ai.base import LLMProvider, ProviderError
from app.ai.registry import override_providers
from app.services.ai_generation import sample_material


class FakeLLM(LLMProvider):
    """Answers based on which generator is asking (detected from the system prompt)."""

    name, model, generative = "fake", "fake-large", True

    def __init__(self, broken: bool = False, fail: bool = False):
        self.broken, self.fail, self.prompts = broken, fail, []

    def complete(self, messages, **kw):
        if self.fail:
            raise ProviderError("fake 429 rate limited")
        system = messages[0].content
        self.prompts.append(messages[-1].content)
        if self.broken:
            return "I'm sorry, I can't produce JSON today."
        if "multiple-choice" in system:
            return json.dumps({"questions": [
                {"question": "What do plants convert sunlight into?", "options": ["Chemical energy", "Sound", "Heat only", "Magnetism"], "answer_index": 0, "explanation": "Photosynthesis stores light as chemical energy."},
                {"question": "Which pigment absorbs light?", "options": ["Melanin", "Chlorophyll", "Keratin", "Hemoglobin"], "answer_index": 1, "explanation": "Chlorophyll in chloroplasts."},
                {"question": "Broken", "options": ["only two", "options"], "answer_index": 0},  # dropped by validation
            ]})
        if "flashcards" in system:
            return '```json\n{"cards": [{"front": "Where does the Calvin cycle get carbon?", "back": "Atmospheric CO2."}]}\n```'
        if "study plans" in system:
            n = int(messages[-1].content.split("-day")[0].split()[-1])
            return json.dumps({"schedule": [{"day": i, "focus": f"Topic {i}", "minutes": 999, "tasks": ["Read", "Practice"]} for i in range(1, n + 1)]})
        if "summarize documents" in system:
            return json.dumps({"summary": "Plants turn light into sugar.", "key_points": ["Chlorophyll absorbs light", "Oxygen is released"]})
        return "Generic answer [1]."

    def stream(self, messages, **kw):
        if self.fail:
            raise ProviderError("fake 401 invalid key")
        yield from ["Plants ", "use light [1]."]


@pytest.fixture()
def fake():
    llm = FakeLLM()
    override_providers(llm=llm)
    return llm


def test_quiz_written_by_llm(client, auth, sample_text, fake):
    r = client.post("/api/v1/learning/quizzes", json={"title": "Plants", "text": sample_text, "num_questions": 3}, headers=auth)
    assert r.status_code == 201, r.text
    quiz = r.json()
    assert quiz["meta"] == {"generator": "llm", "provider": "fake", "model": "fake-large"}
    assert len(quiz["questions"]) == 2  # invalid question dropped
    q = next(q for q in quiz["questions"] if q["question"].startswith("Which pigment"))
    assert q["options"][q["answer_index"]] == "Chlorophyll"  # answer index remapped after shuffling
    answers = [q["answer_index"] for q in quiz["questions"]]
    assert client.post(f"/api/v1/learning/quizzes/{quiz['id']}/submit", json={"answers": answers}, headers=auth).json()["score"] == 1.0


def test_invalid_llm_output_falls_back_to_rules(client, auth, sample_text):
    broken = FakeLLM(broken=True)
    override_providers(llm=broken)
    r = client.post("/api/v1/learning/quizzes", json={"title": "Plants", "text": sample_text, "num_questions": 3}, headers=auth)
    assert r.status_code == 201
    assert r.json()["meta"]["generator"] == "rules" and r.json()["questions"]
    assert len(broken.prompts) == 2  # one retry with feedback before falling back


def test_flashcards_and_plan_by_llm(client, auth, sample_text, fake):
    cards = client.post("/api/v1/learning/flashcards/generate", json={"text": sample_text, "count": 5}, headers=auth).json()
    assert cards[0]["back"] == "Atmospheric CO2." and cards[0]["meta"]["generator"] == "llm"

    plan = client.post("/api/v1/learning/study-plans", json={"title": "Bio", "goal": "Pass exam", "days": 4}, headers=auth).json()
    assert plan["meta"]["generator"] == "llm"
    assert [d["day"] for d in plan["schedule"]] == [1, 2, 3, 4]
    assert all(d["minutes"] == 180 and d["tasks"] for d in plan["schedule"])  # clamped


def test_rule_based_plan_with_mock(client, auth):
    plan = client.post("/api/v1/learning/study-plans", json={"title": "Bio", "days": 3}, headers=auth).json()
    assert plan["meta"]["generator"] == "rules" and len(plan["schedule"]) == 3 and plan["schedule"][0]["tasks"]


def test_document_summary_by_llm_and_plan_from_document(client, auth, sample_text, fake):
    r = client.post("/api/v1/documents", files={"file": ("bio.txt", sample_text.encode(), "text/plain")}, headers=auth)
    doc = client.get(f"/api/v1/documents/{r.json()['id']}", headers=auth).json()
    assert doc["summary"]["summary"] == "Plants turn light into sugar."
    assert doc["summary"]["generator"] == "llm"
    plan = client.post("/api/v1/learning/study-plans", json={"title": "Bio", "days": 2, "document_id": doc["id"]}, headers=auth)
    assert plan.status_code == 201
    assert "Chlorophyll" in fake.prompts[-1]  # document material included in the prompt


def test_long_document_summary_uses_map_reduce(client, auth, fake):
    from app.services.ai_generation import llm_summary

    sections = [f"Section {i}. " + "Plants need light and water to grow. " * 60 for i in range(12)]
    calls = []
    original = fake.complete
    fake.complete = lambda m, **kw: (calls.append(m), original(m, **kw) if "summarize documents" in m[0].content else "- note")[1]
    summary, points = llm_summary(fake, sections)
    assert summary == "Plants turn light into sugar."
    assert len(calls) > 2  # several map calls + one reduce call


def test_sample_material_covers_whole_document():
    parts = [f"PART{i:03d} " + "x" * 990 for i in range(100)]
    out = sample_material(parts, limit=10_000)
    assert len(out) <= 10_000
    picked = [int(seg[:3]) for seg in out.split("PART")[1:]]
    assert picked[0] == 0 and picked[-1] >= 80  # evenly spread, not just the beginning
    assert sample_material(["short", "text"]) == "short\n\ntext"


def test_chat_stream_reports_provider_errors(client, auth):
    override_providers(llm=FakeLLM(fail=True))
    conv = client.post("/api/v1/conversations", json={}, headers=auth).json()
    r = client.post(f"/api/v1/conversations/{conv['id']}/messages/stream", json={"message": "hi"}, headers=auth)
    events = [json.loads(line[6:]) for line in r.text.splitlines() if line.startswith("data: ")]
    assert events[-1]["type"] == "error" and "401" in events[-1]["message"]


def test_non_stream_provider_errors_return_502(client, auth, sample_text):
    override_providers(llm=FakeLLM())
    r = client.post("/api/v1/documents", files={"file": ("bio.txt", sample_text.encode(), "text/plain")}, headers=auth)
    doc_id = r.json()["id"]
    override_providers(llm=FakeLLM(fail=True))
    r = client.post(f"/api/v1/documents/{doc_id}/ask", json={"question": "What is chlorophyll?"}, headers=auth)
    assert r.status_code == 502 and "rate limited" in r.json()["detail"]


def test_system_ai_endpoint_requires_auth(client, auth, fake):
    assert client.get("/api/v1/system/ai").status_code == 401
    data = client.get("/api/v1/system/ai", headers=auth).json()
    assert data["llm"] == {"provider": "fake", "model": "fake-large", "generative": True, "ok": True}
    assert data["embeddings"]["identity"].startswith("mock:")
    assert data["embeddings"]["index"] == {"vectors": 0, "stale": 0, "dim": 384}


def test_misconfigured_provider_is_reported(client, auth, monkeypatch):
    from app.ai import registry
    from app.config import settings

    monkeypatch.setattr(settings, "AI_PROVIDER", "anthropic")
    monkeypatch.setattr(settings, "ANTHROPIC_API_KEY", "")
    registry.reset_providers()
    data = client.get("/api/v1/system/ai", headers=auth).json()
    assert data["llm"]["ok"] is False and "ANTHROPIC_API_KEY" in data["llm"]["error"]
    conv = client.post("/api/v1/conversations", json={}, headers=auth).json()
    r = client.post(f"/api/v1/conversations/{conv['id']}/messages/stream", json={"message": "hi"}, headers=auth)
    assert '"type": "error"' in r.text and "ANTHROPIC_API_KEY" in r.text


def test_reindex_after_embedding_model_change(client, auth, sample_text):
    from app.ai.mock import MockEmbeddingProvider

    client.post("/api/v1/knowledge/notes", json={"title": "Photosynthesis", "body": sample_text}, headers=auth)
    client.post("/api/v1/documents", files={"file": ("bio.txt", sample_text.encode(), "text/plain")}, headers=auth)
    override_providers(embedder=MockEmbeddingProvider(dim=128))  # "switch" embedding model
    status = client.get("/api/v1/system/ai", headers=auth).json()["embeddings"]["index"]
    assert status["stale"] == status["vectors"] > 0
    # Searching with mismatched vectors must not crash; it just finds nothing until re-indexed.
    assert client.get("/api/v1/knowledge/notes/search", params={"q": "chlorophyll"}, headers=auth).json() == []
    r = client.post("/api/v1/system/reindex", headers=auth).json()
    assert r["notes"] == 1 and r["chunks"] >= 1
    assert client.get("/api/v1/system/ai", headers=auth).json()["embeddings"]["index"]["stale"] == 0


def test_init_db_adds_new_columns_to_legacy_database(tmp_path, monkeypatch):
    """A dev DB created by an older version via create_all gets new columns on startup."""
    import sqlalchemy as sa

    from app.db import session as db_session

    eng = sa.create_engine(f"sqlite:///{tmp_path}/legacy.db")
    with eng.begin() as c:
        c.exec_driver_sql("CREATE TABLE quizzes (id INTEGER PRIMARY KEY, user_id INTEGER, document_id INTEGER, title VARCHAR(255), questions JSON, created_at DATETIME)")
    monkeypatch.setattr(db_session, "engine", eng)
    monkeypatch.setattr(db_session, "ensure_extensions", lambda: None)  # this engine is SQLite even in the PG CI job
    db_session.init_db()
    cols = {c["name"] for c in sa.inspect(eng).get_columns("quizzes")}
    assert "meta" in cols
