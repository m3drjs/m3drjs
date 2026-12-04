from app.core.security import create_access_token, decode_access_token, hash_password, verify_password


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.headers["X-Content-Type-Options"] == "nosniff"


def test_password_hashing_roundtrip():
    h = hash_password("correct horse")
    assert h != "correct horse"
    assert verify_password("correct horse", h)
    assert not verify_password("wrong", h)


def test_jwt_roundtrip():
    tok = create_access_token(42)
    assert decode_access_token(tok)["sub"] == "42"
    assert decode_access_token(tok + "x") is None


def test_register_login_me(client, auth):
    r = client.get("/api/v1/auth/me", headers=auth)
    assert r.status_code == 200
    body = r.json()
    assert body["email"] == "alice@example.com"
    assert "hashed_password" not in body


def test_duplicate_register(client, auth):
    r = client.post("/api/v1/auth/register", json={"email": "alice@example.com", "password": "another-pass"})
    assert r.status_code == 409


def test_bad_login(client, auth):
    r = client.post("/api/v1/auth/login", json={"email": "alice@example.com", "password": "nope-nope"})
    assert r.status_code == 401


def test_short_password_rejected(client):
    r = client.post("/api/v1/auth/register", json={"email": "x@example.com", "password": "short"})
    assert r.status_code == 422


def test_protected_requires_token(client):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_update_preferences(client, auth):
    r = client.patch("/api/v1/auth/me", headers=auth, json={"full_name": "Alice A", "preferences": {"theme": "light"}})
    assert r.status_code == 200
    assert r.json()["full_name"] == "Alice A"
    assert r.json()["preferences"]["theme"] == "light"


def test_rate_limit(client):
    from app.core.ratelimit import default_limiter

    old = default_limiter.max_requests
    default_limiter.max_requests = 3
    try:
        codes = [
            client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "whatever1"}).status_code
            for _ in range(5)
        ]
        assert codes[:3] == [401, 401, 401]
        assert codes[3] == 429
    finally:
        default_limiter.max_requests = old
