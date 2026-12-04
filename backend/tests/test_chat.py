import json


def test_conversation_crud_and_chat(client, auth):
    r = client.post("/api/v1/conversations", headers=auth, json={})
    assert r.status_code == 201
    cid = r.json()["id"]

    r = client.post(f"/api/v1/conversations/{cid}/messages", headers=auth, json={"message": "Hello there NEXUS"})
    assert r.status_code == 200
    assert "Hello there NEXUS" in r.json()["content"]

    r = client.get(f"/api/v1/conversations/{cid}", headers=auth)
    data = r.json()
    assert [m["role"] for m in data["messages"]] == ["user", "assistant"]
    assert data["title"].startswith("Hello there")  # auto-titled

    r = client.patch(f"/api/v1/conversations/{cid}", headers=auth, json={"title": "Renamed"})
    assert r.json()["title"] == "Renamed"

    assert len(client.get("/api/v1/conversations", headers=auth).json()) == 1
    assert client.delete(f"/api/v1/conversations/{cid}", headers=auth).status_code == 200
    assert client.get(f"/api/v1/conversations/{cid}", headers=auth).status_code == 404


def test_streaming_sse(client, auth):
    cid = client.post("/api/v1/conversations", headers=auth, json={}).json()["id"]
    with client.stream("POST", f"/api/v1/conversations/{cid}/messages/stream", headers=auth, json={"message": "Stream please"}) as r:
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/event-stream")
        events = [json.loads(line[5:]) for line in r.iter_lines() if line.startswith("data:")]
    tokens = [e for e in events if e["type"] == "token"]
    assert len(tokens) > 3
    assert events[-1]["type"] == "done"
    assert events[-1]["message_id"] is not None


def test_chat_with_documents_rag(client, auth, sample_text):
    client.post("/api/v1/documents", headers=auth, files={"file": ("bio.txt", sample_text.encode(), "text/plain")})
    cid = client.post("/api/v1/conversations", headers=auth, json={}).json()["id"]
    r = client.post(
        f"/api/v1/conversations/{cid}/messages",
        headers=auth,
        json={"message": "What does chlorophyll absorb?", "use_documents": True},
    )
    body = r.json()
    assert "chlorophyll" in body["content"].lower()
    assert body["citations"] and body["citations"][0]["document"] == "bio.txt"


def test_conversation_isolation(client, auth, other_auth):
    cid = client.post("/api/v1/conversations", headers=auth, json={}).json()["id"]
    assert client.get(f"/api/v1/conversations/{cid}", headers=other_auth).status_code == 404
    assert client.post(f"/api/v1/conversations/{cid}/messages", headers=other_auth, json={"message": "hi"}).status_code == 404
    assert client.get("/api/v1/conversations", headers=other_auth).json() == []
