import pytest
from httpx import AsyncClient, ASGITransport

from archive_digest.server import app


@pytest.mark.asyncio
async def test_health():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_upload_returns_task_id(sample_zip):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        with open(sample_zip, "rb") as f:
            resp = await client.post("/upload", files={"file": ("test.zip", f, "application/zip")})
        assert resp.status_code == 200
        data = resp.json()
        assert "task_id" in data
        assert "status" in data


@pytest.mark.asyncio
async def test_upload_rejects_non_archive(tmp_path):
    bad = tmp_path / "readme.txt"
    bad.write_text("hello")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        with open(bad, "rb") as f:
            resp = await client.post("/upload", files={"file": ("readme.txt", f, "text/plain")})
        assert resp.status_code == 400


@pytest.mark.asyncio
async def test_stream_not_found():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/result/nonexistent/stream")
        assert resp.status_code == 404


@pytest.mark.asyncio
async def test_full_upload_to_digest(sample_zip):
    """Full flow: upload → poll SSE → get digest."""
    import asyncio as aio

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        with open(sample_zip, "rb") as f:
            resp = await client.post("/upload", files={"file": ("proj.zip", f, "application/zip")})
        task_id = resp.json()["task_id"]

        events = []
        digest_data = ""
        async with client.stream("GET", f"/result/{task_id}/stream") as stream:
            async for line in stream.aiter_lines():
                if line.startswith("event:"):
                    evt = line.split(": ", 1)[1]
                    events.append(evt)
                elif line.startswith("data:"):
                    data = line[5:]
                    if events and events[-1] == "done":
                        digest_data = data

        assert "progress" in events
        assert "done" in events
        assert len(digest_data) > 0
