from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "GymDashboard API"
    app_env: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+pg8000://postgres:postgres@127.0.0.1:5432/gymdashboard"
    # Optional Alembic-only override. Keep this separate from DATABASE_URL so
    # the app can use Neon pooled connections while migrations use direct ones.
    migration_database_url: str | None = None
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    firebase_project_id: str | None = None
    firebase_service_account_path: str | None = None
    # Optional raw service-account JSON for hosted environments. Store as a secret.
    firebase_service_account_json: str | None = None
    firebase_check_revoked: bool = True
    owner_signup_email: str | None = None

    # Google Drive OAuth (backend only). The refresh token is encrypted at rest.
    google_drive_client_id: str | None = None
    google_drive_client_secret: str | None = None
    google_drive_redirect_uri: str = "http://127.0.0.1:8000/api/v1/integrations/google-drive/callback"
    google_drive_frontend_origin: str = "http://localhost:5173"
    google_drive_token_encryption_key: str | None = None
    google_drive_folder_name: str = "DFitness Member Photos"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
