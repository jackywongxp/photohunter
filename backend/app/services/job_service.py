from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Face, Job, JobStatus, Person, Photo
from app.schemas.job import FaceBox, JobReview, JobSummary, PersonOut, PhotoOut
from app.services.match_service import (
    compute_pending_counts,
    count_photos_for_person,
    get_selected_person_ids,
    photo_matches,
)
from app.services.path_utils import compute_source_fingerprint, validate_directory


async def find_resumable_job(session: AsyncSession, source_path: str) -> Job | None:
    valid, _ = validate_directory(source_path)
    if not valid:
        return None
    source = Path(source_path).resolve()
    fingerprint = compute_source_fingerprint(source)
    result = await session.execute(
        select(Job)
        .where(
            Job.source_path == str(source),
            Job.status.in_([JobStatus.SCANNED.value, JobStatus.DONE.value]),
            Job.source_fingerprint == fingerprint,
        )
        .order_by(Job.updated_at.desc())
    )
    job = result.scalars().first()
    if job and job.status == JobStatus.DONE.value and job.execute_summary:
        return None
    return job


async def job_to_summary(session: AsyncSession, job: Job) -> JobSummary:
    can_resume = False
    if job.status in (JobStatus.SCANNED.value, JobStatus.CREATED.value):
        source = Path(job.source_path)
        if source.exists():
            fp = compute_source_fingerprint(source.resolve())
            can_resume = fp == job.source_fingerprint and job.status == JobStatus.SCANNED.value

    return JobSummary(
        id=job.id,
        source_path=job.source_path,
        destination_path=job.destination_path,
        status=job.status,
        photos_total=job.photos_total,
        photos_scanned=job.photos_scanned,
        photos_skipped=job.photos_skipped,
        source_fingerprint=job.source_fingerprint,
        can_resume=can_resume,
        execute_summary=job.execute_summary,
    )


def thumb_url(job_id: str, thumb_path: str | None) -> str | None:
    if not thumb_path:
        return None
    return f"/api/v1/jobs/{job_id}/assets/thumb/{Path(thumb_path).name}"


def crop_url(job_id: str, crop_path: str | None) -> str | None:
    if not crop_path:
        return None
    return f"/api/v1/jobs/{job_id}/assets/crop/{Path(crop_path).name}"


async def build_review(session: AsyncSession, job_id: str) -> JobReview:
    job = await session.get(Job, job_id)
    if not job:
        raise ValueError("Job not found")

    persons_result = await session.execute(
        select(Person).where(Person.job_id == job_id).order_by(Person.cluster_index)
    )
    persons = list(persons_result.scalars().all())

    person_outs: list[PersonOut] = []
    for person in persons:
        count = await count_photos_for_person(session, person.id)
        person_outs.append(
            PersonOut(
                id=person.id,
                name=person.name,
                selected=person.selected,
                photo_count=count,
                face_crop_url=crop_url(job_id, person.face_crop_path),
            )
        )

    photos_result = await session.execute(
        select(Photo)
        .where(Photo.job_id == job_id, Photo.unreadable.is_(False))
        .options(selectinload(Photo.faces).selectinload(Face.person))
    )
    photos = list(photos_result.scalars().all())
    selected_ids = await get_selected_person_ids(session, job_id)

    def photo_to_out(photo: Photo) -> PhotoOut:
        boxes: list[FaceBox] = []
        for face in photo.faces:
            pname = face.person.name if face.person else None
            boxes.append(
                FaceBox(
                    id=face.id,
                    person_id=face.person_id,
                    person_name=pname,
                    x=face.x,
                    y=face.y,
                    w=face.w,
                    h=face.h,
                    selected_person=bool(face.person_id and face.person_id in selected_ids),
                )
            )
        return PhotoOut(
            id=photo.id,
            rel_path=photo.rel_path,
            excluded=photo.excluded,
            thumb_url=thumb_url(job_id, photo.thumb_path),
            faces=boxes,
        )

    match_photos: list[PhotoOut] = []
    excluded_photos: list[PhotoOut] = []
    for photo in photos:
        if photo.excluded:
            excluded_photos.append(photo_to_out(photo))
        elif await photo_matches(session, photo, selected_ids):
            match_photos.append(photo_to_out(photo))

    counts = await compute_pending_counts(
        session, job_id, job.source_path, job.destination_path
    )

    return JobReview(
        job=await job_to_summary(session, job),
        persons=person_outs,
        match_photos=match_photos,
        excluded_photos=excluded_photos,
        counts=counts,
    )
