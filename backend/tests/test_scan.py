import os
import tempfile
from pathlib import Path

import pytest
import pytest_asyncio
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base
from app.models import Job, JobStatus
from app.services.scan_service import run_scan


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


@pytest.mark.asyncio
async def test_run_scan_completes_without_lazy_load_error(session: AsyncSession, tmp_path: Path):
    source = tmp_path / "source"
    source.mkdir()
    img = Image.new("RGB", (64, 64), color=(200, 150, 120))
    img.save(source / "one.jpg")

    job = Job(source_path=str(source))
    session.add(job)
    await session.commit()
    await session.refresh(job)

    async def progress_cb(_data: dict) -> None:
        pass

    await run_scan(session, job.id, progress_cb)

    refreshed = await session.get(Job, job.id)
    assert refreshed is not None
    assert refreshed.status == JobStatus.SCANNED.value
    assert refreshed.photos_total == 1
    assert refreshed.photos_scanned == 1
