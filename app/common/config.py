from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    postgres_user: str
    postgres_password: str
    postgres_host: str = "db"
    postgres_port: int = 5432
    postgres_db: str
    pool_size: int = 10
    max_overflow: int = 5
    session_secret: str = "123"
    bot_token: str

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    ALLOW_ORIGINS: List[str] = ["*"]

    admin_rpc_secret: str

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()
