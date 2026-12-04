def test_notes_crud_tags_categories(client, auth):
    cat = client.post("/api/v1/knowledge/categories", headers=auth, json={"name": "Science"}).json()
    r = client.post(
        "/api/v1/knowledge/notes",
        headers=auth,
        json={"title": "Black holes", "body": "Black holes bend spacetime and trap light.", "tags": ["Space", "physics"], "category_id": cat["id"]},
    )
    assert r.status_code == 201, r.text
    note = r.json()
    assert sorted(note["tags"]) == ["physics", "space"]
    assert note["category_name"] == "Science"

    r = client.patch(f"/api/v1/knowledge/notes/{note['id']}", headers=auth, json={"is_favorite": True, "tags": ["space"]})
    assert r.json()["is_favorite"] is True and r.json()["tags"] == ["space"]

    assert len(client.get("/api/v1/knowledge/notes?tag=space", headers=auth).json()) == 1
    assert len(client.get("/api/v1/knowledge/notes?favorite=true", headers=auth).json()) == 1
    assert len(client.get("/api/v1/knowledge/notes?query=spacetime", headers=auth).json()) == 1
    assert "space" in client.get("/api/v1/knowledge/tags", headers=auth).json()

    dup = client.post("/api/v1/knowledge/notes", headers=auth, json={"title": "Black holes"})
    assert dup.status_code == 409

    assert client.delete(f"/api/v1/knowledge/notes/{note['id']}", headers=auth).status_code == 200
    assert client.get(f"/api/v1/knowledge/notes/{note['id']}", headers=auth).status_code == 404


def test_semantic_search_and_related(client, auth):
    notes = [
        ("Sourdough bread", "Bread baking with yeast, flour, starter and oven temperature."),
        ("Banana bread", "Baking bread using ripe bananas, flour and sugar in the oven."),
        ("Kubernetes", "Container orchestration with pods, deployments and clusters."),
    ]
    ids = [client.post("/api/v1/knowledge/notes", headers=auth, json={"title": t, "body": b}).json()["id"] for t, b in notes]
    res = client.get("/api/v1/knowledge/notes/search", headers=auth, params={"q": "container clusters pods"}).json()
    assert res[0]["title"] == "Kubernetes"
    related = client.get(f"/api/v1/knowledge/notes/{ids[0]}/related", headers=auth).json()
    assert related[0]["title"] == "Banana bread"


def test_note_isolation(client, auth, other_auth):
    nid = client.post("/api/v1/knowledge/notes", headers=auth, json={"title": "Secret", "body": "private"}).json()["id"]
    assert client.get(f"/api/v1/knowledge/notes/{nid}", headers=other_auth).status_code == 404
    assert client.get("/api/v1/knowledge/notes/search", headers=other_auth, params={"q": "private"}).json() == []
    cat = client.post("/api/v1/knowledge/categories", headers=auth, json={"name": "Mine"}).json()
    r = client.post("/api/v1/knowledge/notes", headers=other_auth, json={"title": "x", "category_id": cat["id"]})
    assert r.status_code == 404
