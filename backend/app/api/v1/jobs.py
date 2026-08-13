import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal, get_db
from app.models import Job, JobStatus, Person, Photo
from app.schemas.job import (
    ExecuteRequest,
    ExecuteResult,
    FolderPickResult,
    JobCreate,
    JobReview,
    JobSummary,
    PathValidate,
    PersonUpdate,
)
from app.services.execute_service import ExecuteError, run_execute, undo_last_execute
from app.services.job_service import build_review, find_resumable_job, job_to_summary
from app.services.path_utils import choose_folder, open_in_finder, validate_directory
from app.services.scan_service import job_dir, request_scan_cancel, run_scan

router = APIRouter(prefix="/jobs", tags=["jobs"])

_scan_tasks: dict[str, asyncio.Task] = {}


async def _run_scan_task(job_id: str) -> None:
    async with AsyncSessionLocal() as session:
        async def progress_cb(_data: dict) -> None:
            pass

        await run_scan(session, job_id, progress_cb)


@router.post("/pick-folder", response_model=FolderPickResult)
async def pick_folder(prompt: str = "Choose folder") -> FolderPickResult:
    path = choose_folder(prompt)
    return FolderPickResult(path=path)


@router.post("/validate-path", response_model=PathValidate)
async def validate_path(body: JobCreate) -> PathValidate:
    valid, error = validate_directory(body.source_path)
    return PathValidate(path=body.source_path, valid=valid, error=error)


@router.get("/resume-check", response_model=JobSummary | None)
async def resume_check(
    source_path: str, session: AsyncSession = Depends(get_db)
) -> JobSummary | None:
    job = await find_resumable_job(session, source_path)
    if not job:
        return None
    return await job_to_summary(session, job)


@router.post("", response_model=JobSummary)
async def create_job(body: JobCreate, session: AsyncSession = Depends(get_db)) -> JobSummary:
    valid, error = validate_directory(body.source_path)
    if not valid:
        raise HTTPException(status_code=400, detail=error or "Invalid Source path.")

    resumable = await find_resumable_job(session, body.source_path)
    if resumable:
        return await job_to_summary(session, resumable)

    job = Job(source_path=str(Path(body.source_path).expanduser().resolve()))
    session.add(job)
    await session.commit()
    await session.refresh(job)
    return await job_to_summary(session, job)


@router.get("/{job_id}", response_model=JobSummary)
async def get_job(job_id: str, session: AsyncSession = Depends(get_db)) -> JobSummary:
    job = await session.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return await job_to_summary(session, job)


@router.get("/{job_id}/review", response_model=JobReview)
async def get_review(job_id: str, session: AsyncSession = Depends(get_db)) -> JobReview:
    try:
        return await build_review(session, job_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{job_id}/scan")
async def start_scan(job_id: str, session: AsyncSession = Depends(get_db)) -> dict[str, str]:
    job = await session.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    task = _scan_tasks.get(job_id)
    if task and not task.done():
        return {"status": "already_running"}

    _scan_tasks[job_id] = asyncio.create_task(_run_scan_task(job_id))
    return {"status": "started"}


@router.post("/{job_id}/scan/cancel")
async def cancel_scan(job_id: str) -> dict[str, str]:
    request_scan_cancel(job_id)
    return {"status": "cancel_requested"}


@router.get("/{job_id}/scan/stream")
async def scan_stream(job_id: str) -> StreamingResponse:
    async def event_generator():
        while True:
            async with AsyncSessionLocal() as session:
                job = await session.get(Job, job_id)
                if not job:
                    yield f"data: {json.dumps({'phase': 'error', 'message': 'Job not found'})}\n\n"
                    break

                payload = {
                    "phase": "scanning" if job.status == JobStatus.SCANNING.value else job.status,
                    "done": job.photos_scanned,
                    "total": job.photos_total,
                    "skipped": job.photos_skipped,
                    "message": job.scan_message,
                }
                yield f"data: {json.dumps(payload)}\n\n"

                if job.status == JobStatus.SCANNED.value:
                    break
                if job.status == JobStatus.CREATED.value and job.scan_message == "Scan cancelled.":
                    break

            await asyncio.sleep(0.4)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.patch("/{job_id}/persons/{person_id}", response_model=JobReview)
async def update_person(
    job_id: str,
    person_id: str,
    body: PersonUpdate,
    session: AsyncSession = Depends(get_db),
) -> JobReview:
    person = await session.get(Person, person_id)
    if not person or person.job_id != job_id:
        raise HTTPException(status_code=404, detail="Person not found.")
    if body.name is not None:
        person.name = body.name.strip() or person.name
    if body.selected is not None:
        person.selected = body.selected
    await session.commit()
    return await build_review(session, job_id)


@router.post("/{job_id}/photos/{photo_id}/exclude", response_model=JobReview)
async def toggle_exclude(
    job_id: str,
    photo_id: str,
    session: AsyncSession = Depends(get_db),
) -> JobReview:
    photo = await session.get(Photo, photo_id)
    if not photo or photo.job_id != job_id:
        raise HTTPException(status_code=404, detail="Photo not found.")
    photo.excluded = not photo.excluded
    await session.commit()
    return await build_review(session, job_id)


@router.post("/{job_id}/execute", response_model=ExecuteResult)
async def execute_job(
    job_id: str,
    body: ExecuteRequest,
    session: AsyncSession = Depends(get_db),
) -> ExecuteResult:
    valid, error = validate_directory(body.destination_path)
    if not valid:
        raise HTTPException(status_code=400, detail=error or "Invalid Destination path.")

    async def progress_cb(_data: dict) -> None:
        pass

    try:
        result = await run_execute(session, job_id, body.destination_path, progress_cb)
    except ExecuteError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return ExecuteResult(
        copied=result["copied"],
        archived=result["archived"],
        bad=result["bad"],
        skipped=result["skipped"],
        skipped_paths=result["skipped_paths"],
        summary=result["summary"],
    )


@router.post("/{job_id}/undo")
async def undo_job(job_id: str, session: AsyncSession = Depends(get_db)) -> dict[str, str]:
    try:
        message = await undo_last_execute(session, job_id)
    except ExecuteError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"message": message}


@router.post("/{job_id}/open-path")
async def open_path(job_id: str, path: str) -> dict[str, bool]:
    ok = open_in_finder(path)
    return {"ok": ok}


@router.get("/{job_id}/assets/thumb/{name}")
async def get_thumb(job_id: str, name: str) -> FileResponse:
    path = job_dir(job_id) / "thumbs" / name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Thumb not found.")
    return FileResponse(path)


@router.get("/{job_id}/assets/crop/{name}")
async def get_crop(job_id: str, name: str) -> FileResponse:
    path = job_dir(job_id) / "crops" / name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Crop not found.")
    return FileResponse(path)


@router.get("/{job_id}/photos/{photo_id}/full")
async def get_full_photo(
    job_id: str, photo_id: str, session: AsyncSession = Depends(get_db)
) -> FileResponse:
    photo = await session.get(Photo, photo_id)
    job = await session.get(Job, job_id)
    if not photo or not job or photo.job_id != job_id:
        raise HTTPException(status_code=404, detail="Photo not found.")
    full = Path(job.source_path) / photo.rel_path
    if not full.is_file():
        raise HTTPException(status_code=404, detail="Photo file missing from Source.")
    return FileResponse(full)
