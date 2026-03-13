from functools import lru_cache
from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Archivision API"
    environment: str = "development"
    debug: bool = True
    log_level: str = "INFO"
    auto_create_tables: bool = True

    # Base de données
    database_url: str = "sqlite:///./archivision.db"

    # Replicate
    replicate_api_token: str | None = None
    cors_origins: list[str] = ["http://localhost:3001"]
    replicate_exterior_model: str = (
        "lucataco/sdxl-controlnet:"
        "06d6fae3b75ab68a28cd2900afa6033166910dd09fd9751047043a5bbb4c184b"
    )
    replicate_interior_model: str = (
        "remodela-ai/virtual_staging_iii:"
        "f4e56752a8fcb4fb0c1cfcbccadcff2dbe68116b138ab52e8f88e97f9e7c09b2"
    )
    replicate_timeout_seconds: int = 120
    replicate_exterior_num_inference_steps: int = 50
    replicate_exterior_condition_scale: float = 0.5
    replicate_interior_num_inference_steps: int = 50
    replicate_interior_condition_scale: float = 0.5
    internal_api_key: str | None = None
    generation_rate_limit: int = 12
    upload_rate_limit: int = 20
    rate_limit_window_seconds: int = 60

    # Uploads
    uploads_dir: str = "uploads"
    results_dir: str = "results"
    cleanup_on_startup: bool = True
    cleanup_retention_days: int = 30
    generation_polling_max_seconds: int = 120

    # Chemin optionnel vers le dossier bin de Poppler pour la conversion PDF -> image.
    # Exemple: "C:\\Program Files\\Archivision\\poppler\\bin"
    poppler_path: str | None = None

    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

