import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


SKIP_DIR_NAMES = {"_archive", "_bad"}
PHOTO_EXTENSIONS = {".jpg", ".jpeg", ".png", ".heic", ".webp"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".avi", ".mkv"}


def choose_folder(prompt: str = "Choose folder") -> str | None:
    script = f'POSIX path of (choose folder with prompt "{prompt}")'
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=600,
            check=False,
        )
        if result.returncode != 0:
            return None
        path = result.stdout.strip()
        return path if path else None
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None


def open_in_finder(path: str) -> bool:
    try:
        subprocess.run(["open", path], check=True, timeout=30)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return False


def validate_directory(path: str) -> tuple[bool, str | None]:
    p = Path(path).expanduser().resolve()
    if not p.exists():
        return False, "That folder does not exist."
    if not p.is_dir():
        return False, "That path is not a folder."
    return True, None


def is_hidden_path(path: Path) -> bool:
    parts = path.parts
    return any(part.startswith(".") for part in parts)


def should_skip_dir(name: str) -> bool:
    return name.startswith(".") or name in SKIP_DIR_NAMES


def is_photo_file(path: Path) -> bool:
    return path.suffix.lower() in PHOTO_EXTENSIONS


def is_video_file(path: Path) -> bool:
    return path.suffix.lower() in VIDEO_EXTENSIONS


def compute_source_fingerprint(source: Path) -> str:
    entries: list[str] = []
    for file_path in sorted(source.rglob("*")):
        if not file_path.is_file():
            continue
        rel = file_path.relative_to(source)
        if is_hidden_path(rel) or any(p in SKIP_DIR_NAMES for p in rel.parts):
            continue
        stat = file_path.stat()
        entries.append(f"{rel}:{stat.st_size}:{int(stat.st_mtime)}")
    digest = hashlib.sha256("\n".join(entries).encode()).hexdigest()
    return digest[:32]


def paths_overlap(source: Path, other: Path) -> bool:
    try:
        other.relative_to(source)
        return True
    except ValueError:
        return False


def resolve_under(source: Path, rel_path: str) -> Path:
    return (source / rel_path).resolve()


def read_json(path: Path) -> dict | list | None:
    if not path.exists():
        return None
    return json.loads(path.read_text())


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2))
