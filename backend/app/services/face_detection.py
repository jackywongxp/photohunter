from __future__ import annotations

import asyncio
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from app.config import get_settings


@lru_cache(maxsize=1)
def get_face_app():
    from insightface.app import FaceAnalysis

    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=0, det_size=(640, 640))
    return app


def load_image_rgb(path: Path) -> np.ndarray | None:
    try:
        if path.suffix.lower() == ".heic":
            from pillow_heif import register_heif_opener

            register_heif_opener()
            img = Image.open(path).convert("RGB")
            return np.array(img)
        img = cv2.imread(str(path))
        if img is None:
            return None
        return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    except Exception:
        return None


def downscale(img: np.ndarray, max_edge: int) -> np.ndarray:
    h, w = img.shape[:2]
    if max(h, w) <= max_edge:
        return img
    scale = max_edge / max(h, w)
    new_w = int(w * scale)
    new_h = int(h * scale)
    return cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)


def detect_faces(image_rgb: np.ndarray) -> list[dict]:
    app = get_face_app()
    faces = app.get(image_rgb)
    results = []
    for face in faces:
        bbox = face.bbox.astype(float)
        x1, y1, x2, y2 = bbox
        emb = face.normed_embedding if hasattr(face, "normed_embedding") else face.embedding
        results.append(
            {
                "x": float(x1),
                "y": float(y1),
                "w": float(x2 - x1),
                "h": float(y2 - y1),
                "embedding": np.array(emb, dtype=np.float32),
            }
        )
    return results


def crop_face(image_rgb: np.ndarray, box: dict, padding: float = 0.15) -> np.ndarray:
    h, w = image_rgb.shape[:2]
    x, y, bw, bh = box["x"], box["y"], box["w"], box["h"]
    pad_x = bw * padding
    pad_y = bh * padding
    x1 = max(0, int(x - pad_x))
    y1 = max(0, int(y - pad_y))
    x2 = min(w, int(x + bw + pad_x))
    y2 = min(h, int(y + bh + pad_y))
    return image_rgb[y1:y2, x1:x2]


async def detect_faces_async(image_rgb: np.ndarray) -> list[dict]:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, detect_faces, image_rgb)
