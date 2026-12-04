from datetime import date, timedelta


def test_projects_tasks_board_report(client, auth):
    proj = client.post("/api/v1/productivity/projects", headers=auth, json={"name": "Launch"}).json()
    t1 = client.post("/api/v1/productivity/tasks", headers=auth, json={"title": "Write docs", "project_id": proj["id"], "priority": "high"}).json()
    client.post("/api/v1/productivity/tasks", headers=auth, json={"title": "Ship", "status": "in_progress"})
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    client.post("/api/v1/productivity/tasks", headers=auth, json={"title": "Late", "due_date": yesterday})

    r = client.patch(f"/api/v1/productivity/tasks/{t1['id']}", headers=auth, json={"status": "done"})
    assert r.json()["status"] == "done"

    board = client.get("/api/v1/productivity/board", headers=auth).json()
    assert [c["status"] for c in board] == ["todo", "in_progress", "done"]
    assert [len(c["tasks"]) for c in board] == [1, 1, 1]

    report = client.get("/api/v1/productivity/report", headers=auth).json()
    assert report["total_tasks"] == 3
    assert report["completed_tasks"] == 1
    assert report["overdue_tasks"] == 1
    assert report["by_priority"]["high"] == 1
    assert len(report["daily_created"]) == 7

    projects = client.get("/api/v1/productivity/projects", headers=auth).json()
    assert projects[0]["task_count"] == 1


def test_task_validation_and_isolation(client, auth, other_auth):
    assert client.post("/api/v1/productivity/tasks", headers=auth, json={"title": "x", "status": "weird"}).status_code == 422
    proj = client.post("/api/v1/productivity/projects", headers=auth, json={"name": "Mine"}).json()
    r = client.post("/api/v1/productivity/tasks", headers=other_auth, json={"title": "steal", "project_id": proj["id"]})
    assert r.status_code == 404
    tid = client.post("/api/v1/productivity/tasks", headers=auth, json={"title": "mine"}).json()["id"]
    assert client.patch(f"/api/v1/productivity/tasks/{tid}", headers=other_auth, json={"status": "done"}).status_code == 404
    assert client.delete(f"/api/v1/productivity/tasks/{tid}", headers=auth).status_code == 200
