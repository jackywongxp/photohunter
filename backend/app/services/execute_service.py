import json
import shutil
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.models import Face, Job, JobStatus, Person, Photo
from app.services.face_memory_service import embedding_from_json, learn_from_execute
from app.services.match_service import get_selected_person_ids, photo_matches
from app.services.path_utils import paths_overlap, resolve_under, write_json


class ExecuteError(Exception):
    def __init__(self, message: str, partial: bool = False):
        super().__init__(message)
        self.partial = partial


def execute_log_path(job_id: str) -> Path:
    settings = get_settings()
    return settings.jobs_dir / job_id / "execute.json"


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


async def run_execute(
    session: AsyncSession,
    job_id: str,
    destination_path: str,
    progress_cb,
) -> dict:
    job = await session.get(Job, job_id)
    if not job:
        raise ExecuteError("Job not found.")

    source = Path(job.source_path).resolve()
    dest = Path(destination_path).resolve()

    if source == dest:
        raise ExecuteError("Source and Destination cannot be the same folder.")

    archive_root = source / "_archive"
    bad_root = source / "_bad"

    selected_ids = await get_selected_person_ids(session, job_id)

    result = await session.execute(
        select(Photo)
        .where(Photo.job_id == job_id, Photo.unreadable.is_(False))
        .options(selectinload(Photo.faces))
    )
    photos = list(result.scalars().all())
    total = len(photos)

    log_entries: list[dict] = []
    copied = 0
    archived = 0
    bad = 0
    skipped = 0
    skipped_paths: list[str] = []

    job.status = JobStatus.EXECUTING.value
    await session.commit()

    for idx, photo in enumerate(photos):
        rel = photo.rel_path
        src_file = resolve_under(source, rel)

        if not src_file.exists():
            continue

        under_dest = paths_overlap(dest, src_file)
        under_archive = paths_overlap(archive_root, src_file)
        under_bad = paths_overlap(bad_root, src_file)
        if under_dest or under_archive or under_bad:
            continue

        is_match = await photo_matches(session, photo, selected_ids)

        await progress_cb(
            {
                "phase": "execute",
                "done": idx,
                "total": total,
                "current": rel,
            }
        )

        try:
            if photo.excluded:
                target = bad_root / rel
                if target.exists():
                    skipped += 1
                    skipped_paths.append(rel)
                    continue
                _ensure_parent(target)
                shutil.move(str(src_file), str(target))
                log_entries.append({"op": "move", "from": str(src_file), "to": str(target)})
                bad += 1
            elif is_match:
                target = dest / rel
                if target.exists():
                    skipped += 1
                    skipped_paths.append(rel)
                    continue
                _ensure_parent(target)
                shutil.copy2(str(src_file), str(target))
                log_entries.append({"op": "copy", "from": str(src_file), "to": str(target)})
                copied += 1
            else:
                target = archive_root / rel
                if target.exists():
                    skipped += 1
                    skipped_paths.append(rel)
                    continue
                _ensure_parent(target)
                shutil.move(str(src_file), str(target))
                log_entries.append({"op": "move", "from": str(src_file), "to": str(target)})
                archived += 1
        except OSError as exc:
            if exc.errno == 28:
                await undo_from_log(log_entries)
                raise ExecuteError("Disk full. Undoing this Execute.", partial=True)
            raise ExecuteError(str(exc))

    # Face memory: learn from named selected persons on matches
    for person_id in selected_ids:
        person = await session.get(Person, person_id)
        if not person or person.name.startswith("Person"):
            continue
        embeddings = []
        for photo in photos:
            if photo.excluded:
                continue
            if not await photo_matches(session, photo, selected_ids):
                continue
            for face in photo.faces:
                if face.person_id == person_id:
                    emb = embedding_from_json(face.embedding)
                    if emb is not None:
                        embeddings.append(emb)
        if embeddings:
            learn_from_execute(person.name, embeddings)

    write_json(
        execute_log_path(job_id),
        {
            "destination": str(dest),
            "entries": log_entries,
        },
    )

    summary = (
        f"Copied {copied} Photos. Moved {archived} to Archive. "
        f"Moved {bad} to Bad. Skipped {skipped}."
    )
    job.destination_path = str(dest)
    job.status = JobStatus.DONE.value
    job.execute_summary = summary
    await session.commit()

    return {
        "copied": copied,
        "archived": archived,
        "bad": bad,
        "skipped": skipped,
        "skipped_paths": skipped_paths,
        "summary": summary,
    }


async def undo_from_log(entries: list[dict]) -> None:
    for entry in reversed(entries):
        op = entry["op"]
        src = Path(entry["from"])
        dst = Path(entry["to"])
        if op == "copy":
            if dst.exists():
                dst.unlink()
        elif op == "move":
            if dst.exists():
                _ensure_parent(src)
                shutil.move(str(dst), str(src))


async def undo_last_execute(session: AsyncSession, job_id: str) -> str:
    path = execute_log_path(job_id)
    if not path.exists():
        raise ExecuteError("Nothing to Undo for this Job.")

    data = json.loads(path.read_text())
    entries = data.get("entries", [])
    await undo_from_log(entries)
    path.unlink(missing_ok=True)

    job = await session.get(Job, job_id)
    if job:
        job.execute_summary = None
        job.status = JobStatus.SCANNED.value
        await session.commit()

    return "Undo complete. Photos restored to Source where possible."
