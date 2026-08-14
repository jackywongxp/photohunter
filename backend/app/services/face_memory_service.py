import json
from pathlib import Path

import numpy as np

from app.config import get_settings


def _load_memory() -> dict[str, list[list[float]]]:
    settings = get_settings()
    path = settings.face_memory_path
    if not path.exists():
        return {}
    data = json.loads(path.read_text())
    return {k: v for k, v in data.items() if isinstance(v, list)}


def _save_memory(data: dict[str, list[list[float]]]) -> None:
    settings = get_settings()
    path = settings.face_memory_path
    path.write_text(json.dumps(data, indent=2))


def cosine_distance(a: np.ndarray, b: np.ndarray) -> float:
    na = np.linalg.norm(a)
    nb = np.linalg.norm(b)
    if na == 0 or nb == 0:
        return 1.0
    return 1.0 - float(np.dot(a, b) / (na * nb))


def best_name_match(embedding: np.ndarray, threshold: float = 0.35) -> str | None:
    memory = _load_memory()
    best_name: str | None = None
    best_dist = threshold
    for name, vectors in memory.items():
        for vec in vectors:
            dist = cosine_distance(embedding, np.array(vec, dtype=np.float32))
            if dist < best_dist:
                best_dist = dist
                best_name = name
    return best_name


def learn_from_execute(name: str, embeddings: list[np.ndarray]) -> None:
    if not name or name.strip().startswith("Person"):
        return
    memory = _load_memory()
    bucket = memory.setdefault(name.strip(), [])
    for emb in embeddings:
        vec = emb.astype(np.float32).tolist()
        if not any(cosine_distance(emb, np.array(v, dtype=np.float32)) < 0.15 for v in bucket):
            bucket.append(vec)
    _save_memory(memory)


def embedding_to_json(emb: np.ndarray) -> str:
    return json.dumps(emb.astype(np.float32).tolist())


def embedding_from_json(raw: str | None) -> np.ndarray | None:
    if not raw:
        return None
    return np.array(json.loads(raw), dtype=np.float32)
