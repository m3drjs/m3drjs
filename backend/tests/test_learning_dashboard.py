def test_quiz_generation_and_submit(client, auth, sample_text):
    r = client.post("/api/v1/learning/quizzes", headers=auth, json={"title": "Bio quiz", "text": sample_text, "num_questions": 4})
    assert r.status_code == 201, r.text
    quiz = r.json()
    assert 1 <= len(quiz["questions"]) <= 4
    q0 = quiz["questions"][0]
    assert len(q0["options"]) == 4 and "_____" in q0["question"]

    answers = [q["answer_index"] for q in quiz["questions"]]
    res = client.post(f"/api/v1/learning/quizzes/{quiz['id']}/submit", headers=auth, json={"answers": answers}).json()
    assert res["score"] == 1.0


def test_quiz_from_document(client, auth, sample_text):
    doc = client.post("/api/v1/documents", headers=auth, files={"file": ("bio.txt", sample_text.encode(), "text/plain")}).json()
    r = client.post("/api/v1/learning/quizzes", headers=auth, json={"title": "Doc quiz", "document_id": doc["id"]})
    assert r.status_code == 201
    assert r.json()["document_id"] == doc["id"]


def test_flashcards_and_review(client, auth, sample_text):
    cards = client.post("/api/v1/learning/flashcards/generate", headers=auth, json={"text": sample_text, "count": 3}).json()
    assert len(cards) == 3
    manual = client.post("/api/v1/learning/flashcards", headers=auth, json={"front": "Q?", "back": "A"}).json()
    r = client.post(f"/api/v1/learning/flashcards/{manual['id']}/review", headers=auth, json={"rating": 3}).json()
    assert r["ease"] > 2.5 and r["last_reviewed"]
    assert len(client.get("/api/v1/learning/flashcards", headers=auth).json()) == 4


def test_study_plan_sessions_progress(client, auth):
    plan = client.post("/api/v1/learning/study-plans", headers=auth, json={"title": "Learn Rust", "goal": "Ownership", "days": 5}).json()
    assert len(plan["schedule"]) == 5
    client.post("/api/v1/learning/sessions", headers=auth, json={"study_plan_id": plan["id"], "duration_minutes": 30, "score": 0.8})
    prog = client.get("/api/v1/learning/progress", headers=auth).json()
    assert prog["total_study_plans"] == 1 and prog["total_minutes"] == 30


def test_dashboard(client, auth, other_auth, sample_text):
    client.post("/api/v1/documents", headers=auth, files={"file": ("bio.txt", sample_text.encode(), "text/plain")})
    client.post("/api/v1/productivity/tasks", headers=auth, json={"title": "Task A"})
    client.post("/api/v1/knowledge/notes", headers=auth, json={"title": "N1", "body": "hello"})
    d = client.get("/api/v1/dashboard", headers=auth).json()
    assert d["counts"]["documents"] == 1
    assert d["counts"]["notes"] == 1
    assert d["counts"]["tasks_total"] == 1
    assert d["pending_tasks"][0]["title"] == "Task A"
    assert d["insights"]
    other = client.get("/api/v1/dashboard", headers=other_auth).json()
    assert other["counts"]["documents"] == 0
