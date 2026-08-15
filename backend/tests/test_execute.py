import asyncio
import os
import tempfile
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base
from app.models import Face, Job, JobStatus, Person, Photo
from app.services.execute_service import run_execute, undo_last_execute
from app.services.face_memory_service import _load_memory, learn_from_execute
from app.services.match_service import compute_pending_counts, photo_matches
from app.services.path_utils import compute_source_fingerprint


@pytest_asyncio.fixture
async def session():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    engine = create_async_engine(f"sqlite+aiosqlite:///{path}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()
    Path(path).unlink(missing_ok=True)


@pytest_asyncio.fixture
async def job_with_files(session: AsyncSession, tmp_path: Path):
    source = tmp_path / "source"
    dest = tmp_path / "dest"
    source.mkdir()
    dest.mkdir()

    (source / "a.jpg").write_bytes(b"fake")
    (source / "sub").mkdir()
    (source / "sub" / "b.jpg").write_bytes(b"fake2")

    job = Job(source_path=str(source), status=JobStatus.SCANNED.value)
    session.add(job)
    await session.flush()

    person = Person(job_id=job.id, name="Alex", selected=True)
    session.add(person)
    await session.flush()

    photo_match = Photo(job_id=job.id, rel_path="a.jpg")
    photo_other = Photo(job_id=job.id, rel_path="sub/b.jpg", excluded=True)
    session.add_all([photo_match, photo_other])
    await session.flush()

    session.add(
        Face(
            photo_id=photo_match.id,
            person_id=person.id,
            x=0.1,
            y=0.1,
            w=0.2,
            h=0.2,
        )
    )
    await session.commit()
    return job, source, dest


@pytest.mark.asyncio
async def test_copy_match_stays_in_source(session: AsyncSession, job_with_files):
    job, source, dest = job_with_files

    async def progress_cb(_):
        pass

    result = await run_execute(session, job.id, str(dest), progress_cb)
    assert result["copied"] == 1
    assert (source / "a.jpg").exists()
    assert (dest / "a.jpg").exists()


@pytest.mark.asyncio
async def test_exclude_moves_to_bad(session: AsyncSession, job_with_files):
    job, source, dest = job_with_files

    async def progress_cb(_):
        pass

    await run_execute(session, job.id, str(dest), progress_cb)
    assert not (source / "sub" / "b.jpg").exists()
    assert (source / "_bad" / "sub" / "b.jpg").exists()


@pytest.mark.asyncio
async def test_undo_restores(session: AsyncSession, job_with_files):
    job, source, dest = job_with_files

    async def progress_cb(_):
        pass

    await run_execute(session, job.id, str(dest), progress_cb)
    await undo_last_execute(session, job.id)
    assert (source / "a.jpg").exists()
    assert not (dest / "a.jpg").exists()
    assert (source / "sub" / "b.jpg").exists()


@pytest.mark.asyncio
async def test_match_or_logic(session: AsyncSession, tmp_path: Path):
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    source = tmp_path / "src"
    source.mkdir()
    job = Job(source_path=str(source), status=JobStatus.SCANNED.value)
    session.add(job)
    await session.flush()

    p1 = Person(job_id=job.id, name="A", selected=True)
    p2 = Person(job_id=job.id, name="B", selected=True)
    session.add_all([p1, p2])
    await session.flush()

    photo = Photo(job_id=job.id, rel_path="x.jpg")
    session.add(photo)
    await session.flush()
    session.add(Face(photo_id=photo.id, person_id=p1.id, x=0, y=0, w=0.1, h=0.1))
    await session.commit()

    result = await session.execute(
        select(Photo).where(Photo.id == photo.id).options(selectinload(Photo.faces))
    )
    loaded = result.scalar_one()
    assert await photo_matches(session, loaded, {p1.id, p2.id})


@pytest.mark.asyncio
async def test_fingerprint_changes(tmp_path: Path):
    source = tmp_path / "src"
    source.mkdir()
    (source / "one.jpg").write_bytes(b"x")
    fp1 = compute_source_fingerprint(source)
    (source / "two.jpg").write_bytes(b"y")
    fp2 = compute_source_fingerprint(source)
    assert fp1 != fp2


def test_face_memory_learn_named_only(tmp_path, monkeypatch):
    from app.config import Settings

    settings = Settings(photohunter_home=tmp_path)
    monkeypatch.setattr("app.services.face_memory_service.get_settings", lambda: settings)
    import numpy as np

    learn_from_execute("Person 1", [np.ones(512, dtype=np.float32)])
    assert _load_memory() == {}
    learn_from_execute("Alex", [np.ones(512, dtype=np.float32)])
    assert "Alex" in _load_memory()
