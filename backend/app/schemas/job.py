from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class JobCreate(BaseModel):
    source_path: str


class JobSummary(BaseModel):
    id: str
    source_path: str
    destination_path: str | None
    status: str
    photos_total: int
    photos_scanned: int
    photos_skipped: int
    source_fingerprint: str | None
    can_resume: bool = False
    execute_summary: str | None = None


class FaceBox(BaseModel):
    id: str
    person_id: str | None
    person_name: str | None
    x: float
    y: float
    w: float
    h: float
    selected_person: bool = False


class PersonOut(BaseModel):
    id: str
    name: str
    selected: bool
    photo_count: int
    face_crop_url: str | None


class PhotoOut(BaseModel):
    id: str
    rel_path: str
    excluded: bool
    thumb_url: str | None
    faces: list[FaceBox]


class JobReview(BaseModel):
    job: JobSummary
    persons: list[PersonOut]
    match_photos: list[PhotoOut]
    excluded_photos: list[PhotoOut]
    counts: dict[str, int]


class PersonUpdate(BaseModel):
    name: str | None = None
    selected: bool | None = None


class ExecuteRequest(BaseModel):
    destination_path: str


class ExecuteProgress(BaseModel):
    phase: str
    done: int
    total: int
    current: str | None = None
    message: str | None = None


class ExecuteResult(BaseModel):
    copied: int
    archived: int
    bad: int
    skipped: int
    skipped_paths: list[str] = Field(default_factory=list)
    summary: str


class FolderPickResult(BaseModel):
    path: str | None


class ScanProgress(BaseModel):
    phase: str
    done: int
    total: int
    skipped: int
    message: str | None = None


class PathValidate(BaseModel):
    path: str
    valid: bool
    error: str | None = None
