import io

from pypdf import PdfWriter

from app.services.document_service import chunk_pages


def _make_pdf_bytes(pages_text: list[str]) -> bytes:
    """Build a small text PDF without extra dependencies."""
    objs = []
    page_ids = []
    font_id = 3 + 2 * len(pages_text)
    for i, text in enumerate(pages_text):
        content = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
        page_ids.append(3 + 2 * i)
        objs.append((3 + 2 * i, f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {4 + 2 * i} 0 R /Resources << /Font << /F1 {font_id} 0 R >> >> >>".encode()))
        objs.append((4 + 2 * i, b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream"))
    objs.insert(0, (2, f"<< /Type /Pages /Kids [{' '.join(f'{p} 0 R' for p in page_ids)}] /Count {len(page_ids)} >>".encode()))
    objs.insert(0, (1, b"<< /Type /Catalog /Pages 2 0 R >>"))
    objs.append((font_id, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"))
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = {}
    for num, body in objs:
        offsets[num] = out.tell()
        out.write(f"{num} 0 obj\n".encode() + body + b"\nendobj\n")
    xref = out.tell()
    n = len(objs) + 1
    out.write(f"xref\n0 {n}\n0000000000 65535 f \n".encode())
    for i in range(1, n):
        out.write(f"{offsets[i]:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {n} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
    return out.getvalue()


def test_chunking_overlap_and_pages():
    pages = ["Sentence one is here. " * 40, "Second page talks about rockets. " * 40]
    chunks = chunk_pages(pages, max_chars=300, overlap=60)
    assert len(chunks) > 4
    assert all(len(c[0]) <= 300 for c in chunks)
    assert chunks[0][1] == 1 and chunks[-1][2] == 2
    # Overlap: consecutive chunks share text
    assert chunks[0][0].split(". ")[-1][:10] in chunks[1][0]


def test_upload_txt_summary_and_ask(client, auth, sample_text):
    r = client.post("/api/v1/documents", headers=auth, files={"file": ("notes.txt", sample_text.encode(), "text/plain")})
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc["status"] == "ready"
    assert doc["summary"]["summary"]
    assert len(doc["summary"]["key_points"]) >= 1

    r = client.post(f"/api/v1/documents/{doc['id']}/ask", headers=auth, json={"question": "What does the Calvin cycle use?"})
    assert r.status_code == 200
    body = r.json()
    assert "carbon dioxide" in body["answer"].lower()
    assert body["citations"][0]["page"] == 1

    detail = client.get(f"/api/v1/documents/{doc['id']}", headers=auth).json()
    assert len(detail["chunks"]) >= 1
    assert client.get(f"/api/v1/documents/{doc['id']}/summary", headers=auth).json()["summary"]


def test_upload_pdf(client, auth):
    pdf = _make_pdf_bytes(["Quantum computers use qubits.", "Entanglement links qubits together."])
    PdfWriter  # imported to ensure pypdf is available
    r = client.post("/api/v1/documents", headers=auth, files={"file": ("q.pdf", pdf, "application/pdf")})
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc["page_count"] == 2
    assert doc["status"] == "ready"
    r = client.post(f"/api/v1/documents/{doc['id']}/ask", headers=auth, json={"question": "What links qubits?"})
    assert "entanglement" in r.json()["answer"].lower()


def test_reject_bad_type_and_empty(client, auth):
    r = client.post("/api/v1/documents", headers=auth, files={"file": ("x.exe", b"MZ...", "application/octet-stream")})
    assert r.status_code == 415
    r = client.post("/api/v1/documents", headers=auth, files={"file": ("e.txt", b"", "text/plain")})
    assert r.status_code == 422


def test_document_isolation_and_delete(client, auth, other_auth, sample_text):
    doc = client.post("/api/v1/documents", headers=auth, files={"file": ("a.txt", sample_text.encode(), "text/plain")}).json()
    assert client.get(f"/api/v1/documents/{doc['id']}", headers=other_auth).status_code == 404
    assert client.post(f"/api/v1/documents/{doc['id']}/ask", headers=other_auth, json={"question": "x"}).status_code == 404
    assert client.delete(f"/api/v1/documents/{doc['id']}", headers=other_auth).status_code == 404
    assert client.delete(f"/api/v1/documents/{doc['id']}", headers=auth).status_code == 200
    assert client.get("/api/v1/documents", headers=auth).json() == []
