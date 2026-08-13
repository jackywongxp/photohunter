from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Face, Person, Photo


async def get_selected_person_ids(session: AsyncSession, job_id: str) -> set[str]:
    rows = await session.execute(
        select(Person.id).where(Person.job_id == job_id, Person.selected.is_(True))
    )
    return set(rows.scalars().all())


async def photo_matches(
    session: AsyncSession,
    photo: Photo,
    selected_ids: set[str],
) -> bool:
    if photo.excluded:
        return False
    if not selected_ids:
        return False
    for face in photo.faces:
        if face.person_id and face.person_id in selected_ids:
            return True
    return False


async def count_photos_for_person(session: AsyncSession, person_id: str) -> int:
    result = await session.execute(
        select(Photo.id)
        .join(Face, Face.photo_id == Photo.id)
        .where(Face.person_id == person_id)
        .distinct()
    )
    return len(result.scalars().all())


async def compute_pending_counts(
    session: AsyncSession,
    job_id: str,
    source_path: str,
    destination_path: str | None,
) -> dict[str, int]:
    from pathlib import Path

    from app.services.path_utils import paths_overlap, resolve_under

    selected_ids = await get_selected_person_ids(session, job_id)
    source = Path(source_path).resolve()

    result = await session.execute(
        select(Photo)
        .where(Photo.job_id == job_id, Photo.unreadable.is_(False))
        .options(selectinload(Photo.faces))
    )
    photos = list(result.scalars().all())

    dest = Path(destination_path).resolve() if destination_path else None
    archive_root = source / "_archive"
    bad_root = source / "_bad"

    copied = 0
    archived = 0
    bad = 0
    skipped = 0

    for photo in photos:
        rel = photo.rel_path
        abs_photo = resolve_under(source, rel)

        under_dest = dest and paths_overlap(dest, abs_photo)
        under_archive = paths_overlap(archive_root, abs_photo)
        under_bad = paths_overlap(bad_root, abs_photo)
        if under_dest or under_archive or under_bad:
            continue

        is_match = await photo_matches(session, photo, selected_ids)

        if photo.excluded:
            target = bad_root / rel
            if target.exists():
                skipped += 1
            else:
                bad += 1
        elif is_match:
            if dest:
                target = dest / rel
                if target.exists():
                    skipped += 1
                else:
                    copied += 1
        else:
            target = archive_root / rel
            if target.exists():
                skipped += 1
            else:
                archived += 1

    return {
        "copy": copied,
        "archive": archived,
        "bad": bad,
        "skip": skipped,
    }


async def load_job_photos(session: AsyncSession, job_id: str) -> list[Photo]:
    result = await session.execute(
        select(Photo)
        .where(Photo.job_id == job_id)
        .options(selectinload(Photo.faces).selectinload(Face.person))
    )
    return list(result.scalars().all())
