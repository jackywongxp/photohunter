import asyncio
import shutil
import uuid
from collections import defaultdict
from pathlib import Path

import cv2
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import Face, Job, JobStatus, Person, Photo
from app.services.cluster_service import cluster_embeddings
from app.services.face_detection import (
    crop_face,
    detect_faces_async,
    downscale,
    load_image_rgb,
)
from app.services.face_memory_service import best_name_match, embedding_to_json
from app.services.path_utils import (
    compute_source_fingerprint,
    is_hidden_path,
    is_photo_file,
    is_video_file,
    should_skip_dir,
)

_scan_cancel_flags: dict[str, bool] = {}


def request_scan_cancel(job_id: str) -> None:
    _scan_cancel_flags[job_id] = True


def clear_scan_cancel(job_id: str) -> None:
    _scan_cancel_flags.pop(job_id, None)


def is_scan_cancelled(job_id: str) -> bool:
    return _scan_cancel_flags.get(job_id, False)


def job_dir(job_id: str) -> Path:
    settings = get_settings()
    path = settings.jobs_dir / job_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def iter_source_photos(source: Path) -> list[Path]:
    files: list[Path] = []
    for path in source.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(source)
        if is_hidden_path(rel) or any(should_skip_dir(p) for p in rel.parts[:-1]):
            continue
        if is_photo_file(path):
            files.append(path)
    return sorted(files)


async def run_scan(session: AsyncSession, job_id: str, progress_cb) -> None:
    settings = get_settings()
    clear_scan_cancel(job_id)

    job = await session.get(Job, job_id)
    if not job:
        return

    source = Path(job.source_path).resolve()
    job.status = JobStatus.SCANNING.value
    job.source_fingerprint = compute_source_fingerprint(source)
    await session.commit()

    # Clear prior scan data without lazy-loading relationships in async context.
    await session.execute(delete(Photo).where(Photo.job_id == job_id))
    await session.execute(delete(Person).where(Person.job_id == job_id))
    await session.commit()

    photo_paths = iter_source_photos(source)
    skipped = 0
    job.photos_total = len(photo_paths)
    job.photos_scanned = 0
    job.photos_skipped = 0
    await session.commit()

    all_face_data: list[dict] = []
    thumb_dir = job_dir(job_id) / "thumbs"
    crop_dir = job_dir(job_id) / "crops"
    thumb_dir.mkdir(parents=True, exist_ok=True)
    crop_dir.mkdir(parents=True, exist_ok=True)

    for idx, file_path in enumerate(photo_paths):
        if is_scan_cancelled(job_id):
            job.status = JobStatus.CREATED.value
            job.scan_message = "Scan cancelled."
            await session.commit()
            return

        rel = str(file_path.relative_to(source))
        await progress_cb(
            {
                "phase": "scan",
                "done": idx,
                "total": len(photo_paths),
                "skipped": skipped,
                "message": rel,
            }
        )

        img = load_image_rgb(file_path)
        if img is None:
            skipped += 1
            photo = Photo(job_id=job_id, rel_path=rel, unreadable=True)
            session.add(photo)
            await session.commit()
            continue

        img = downscale(img, settings.max_image_edge)
        h, w = img.shape[:2]

        thumb_name = f"{uuid.uuid4().hex}.jpg"
        thumb_path = thumb_dir / thumb_name
        cv2.imwrite(str(thumb_path), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))

        photo = Photo(
            job_id=job_id,
            rel_path=rel,
            thumb_path=str(thumb_path),
            width=w,
            height=h,
        )
        session.add(photo)
        await session.flush()

        faces = await detect_faces_async(img)
        for face in faces:
            crop = crop_face(img, face)
            crop_name = f"{uuid.uuid4().hex}.jpg"
            crop_path = crop_dir / crop_name
            cv2.imwrite(str(crop_path), cv2.cvtColor(crop, cv2.COLOR_RGB2BGR))
            all_face_data.append(
                {
                    "photo_id": photo.id,
                    "x": face["x"] / w,
                    "y": face["y"] / h,
                    "w": face["w"] / w,
                    "h": face["h"] / h,
                    "embedding": face["embedding"],
                    "crop_path": str(crop_path),
                }
            )

        job.photos_scanned += 1
        await session.commit()

    job.photos_skipped = skipped
    await session.commit()

    if not all_face_data:
        job.status = JobStatus.SCANNED.value
        await session.commit()
        await progress_cb(
            {
                "phase": "done",
                "done": len(photo_paths),
                "total": len(photo_paths),
                "skipped": skipped,
                "message": "No Faces found.",
            }
        )
        return

    embeddings = [f["embedding"] for f in all_face_data]
    labels = cluster_embeddings(embeddings)

    cluster_faces: dict[int, list[dict]] = defaultdict(list)
    for label, data in zip(labels, all_face_data, strict=True):
        if label is None:
            face_row = Face(
                photo_id=data["photo_id"],
                x=data["x"],
                y=data["y"],
                w=data["w"],
                h=data["h"],
                embedding=embedding_to_json(data["embedding"]),
                crop_path=data["crop_path"],
            )
            session.add(face_row)
        else:
            cluster_faces[label].append(data)

    person_by_cluster: dict[int, Person] = {}
    for cluster_idx in sorted(cluster_faces.keys()):
        faces_in_cluster = cluster_faces[cluster_idx]
        rep = faces_in_cluster[0]
        suggested = best_name_match(rep["embedding"])
        name = suggested or f"Person {cluster_idx + 1}"
        person = Person(
            job_id=job_id,
            name=name,
            face_crop_path=rep["crop_path"],
            cluster_index=cluster_idx,
        )
        session.add(person)
        await session.flush()
        person_by_cluster[cluster_idx] = person

        for data in faces_in_cluster:
            face_row = Face(
                photo_id=data["photo_id"],
                person_id=person.id,
                x=data["x"],
                y=data["y"],
                w=data["w"],
                h=data["h"],
                embedding=embedding_to_json(data["embedding"]),
                crop_path=data["crop_path"],
            )
            session.add(face_row)

    await session.commit()
    job.status = JobStatus.SCANNED.value
    await session.commit()

    await progress_cb(
        {
            "phase": "done",
            "done": len(photo_paths),
            "total": len(photo_paths),
            "skipped": skipped,
            "message": "Scan complete.",
        }
    )


async def count_videos_skipped(source: Path) -> int:
    count = 0
    for path in source.rglob("*"):
        if path.is_file() and is_video_file(path):
            rel = path.relative_to(source)
            if not is_hidden_path(rel):
                count += 1
    return count
