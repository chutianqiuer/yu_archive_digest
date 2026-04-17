from __future__ import annotations

import asyncio
import tempfile
import uuid
from enum import Enum
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from archive_digest.core import extract_archive, filter_files, generate_digest

app = FastAPI(title="archive-digest", version="0.1.0")


class TaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    DONE = "done"
    ERROR = "error"


class TaskState:
    def __init__(self) -> None:
        self.status: TaskStatus = TaskStatus.PENDING
        self.digest: str = ""
        self.error: str = ""
        self.progress: list[str] = []
        self._event = asyncio.Event()

    def set_done(self, digest: str) -> None:
        self.digest = digest
        self.status = TaskStatus.DONE
        self._event.set()

    def set_error(self, error: str) -> None:
        self.error = error
        self.status = TaskStatus.ERROR
        self._event.set()

    def add_progress(self, msg: str) -> None:
        self.progress.append(msg)


_tasks: dict[str, TaskState] = {}


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/upload")
async def upload(file: UploadFile = File(...)) -> dict:
    if not file.filename:
        raise HTTPException(400, "No filename provided")

    suffix = Path(file.filename).suffix.lower()
    name = file.filename.lower()

    valid = (
        suffix in {".zip", ".tar", ".gz", ".bz2", ".xz", ".tgz"}
        or name.endswith(".tar.gz")
        or name.endswith(".tar.bz2")
        or name.endswith(".tar.xz")
    )
    if not valid:
        raise HTTPException(400, f"Unsupported format: {file.filename}")

    content = await file.read()
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)

    task_id = uuid.uuid4().hex[:12]
    state = TaskState()
    _tasks[task_id] = state

    asyncio.create_task(_process_archive(task_id, tmp_path))

    return {"task_id": task_id, "status": state.status.value}


async def _process_archive(task_id: str, archive_path: Path) -> None:
    state = _tasks[task_id]
    state.status = TaskStatus.PROCESSING

    try:
        state.add_progress("Extracting archive...")
        files = await extract_archive(archive_path)
        state.add_progress(f"Extracted {len(files)} files")

        state.add_progress("Filtering files...")
        filtered = filter_files(files, gitignore_patterns=[])
        state.add_progress(f"Kept {len(filtered)} files after filtering")

        state.add_progress("Generating digest...")
        digest = generate_digest(filtered)
        state.add_progress("Done!")
        state.set_done(digest)
    except Exception as e:
        state.set_error(str(e))
    finally:
        archive_path.unlink(missing_ok=True)


@app.get("/result/{task_id}/stream")
async def stream_result(task_id: str) -> StreamingResponse:
    if task_id not in _tasks:
        raise HTTPException(404, "Task not found")

    state = _tasks[task_id]

    async def event_stream():
        last_idx = 0
        while True:
            while last_idx < len(state.progress):
                msg = state.progress[last_idx]
                yield f"event: progress\ndata: {msg}\n\n"
                last_idx += 1

            if state.status == TaskStatus.DONE:
                yield f"event: done\ndata: {state.digest}\n\n"
                return
            elif state.status == TaskStatus.ERROR:
                yield f"event: error\ndata: {state.error}\n\n"
                return

            await asyncio.sleep(0.2)

    return StreamingResponse(event_stream(), media_type="text/event-stream")
