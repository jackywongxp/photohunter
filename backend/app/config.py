from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    photohunter_home: Path = Path.home() / ".photohunter"
    cors_origins: str = "http://127.0.0.1:5173,http://localhost:5173"
    debug: bool = True
    cluster_distance: float = 0.38
    min_cluster_size: int = 2
    max_image_edge: int = 1920
    thumb_size: int = 320

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def database_url(self) -> str:
        db_path = self.photohunter_home / "photohunter.db"
        return f"sqlite+aiosqlite:///{db_path}"

    @property
    def jobs_dir(self) -> Path:
        return self.photohunter_home / "jobs"

    @property
    def face_memory_path(self) -> Path:
        return self.photohunter_home / "face_memory.json"


@lru_cache
def get_settings() -> Settings:
    return Settings()
