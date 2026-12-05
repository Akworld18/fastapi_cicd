from pydantic_settings import BaseSettings,SettingsConfigDict

class Settings(BaseSettings):
    database_url: str
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    debug: bool = False
    # --- Redis / Celery ---
    redis_url: str = "redis://redis:6379/0"
    celery_broker_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/0"

    # --- Login rate limiting ---
    login_failure_limit: int = 5
    login_lockout_seconds: int = 900  # 15 minutes

    # --- Email ---
    email_backend: str = "console"  # "console" or "smtp"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True
    from_email: str = "billing@example.com"
    model_config = SettingsConfigDict(env_file=".env",env_file_encoding = "utf-8",extra="ignore")

    @property
    def database_sync_url(self) -> str:
        return self.database_url.replace("postgresql+asyncpg", "postgresql+psycopg2")
    

settings = Settings()