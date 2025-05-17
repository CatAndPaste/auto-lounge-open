from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    postgres_user: str
    postgres_password: str
    postgres_host: str = "db"
    postgres_port: int = 5432
    postgres_db: str
    pool_size: int = 20
    max_overflow: int = 5

    bot_token: str
    bot_webhook_host: str
    bot_webhook_port: int
    bot_webhook_prefix: str
    bot_webhook_path: str

    vin_partner_id: str
    vin_secret: str

    admin_rpc_secret: str

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def database_url(self) -> str:  # → postgresql+asyncpg://user:pw@host/db
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()
