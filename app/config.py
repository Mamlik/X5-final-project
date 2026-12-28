import secrets

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    postgres_password: str
    postgres_host: str = "db"
    calendar_base_url: str = "http://calendar:9000"
    signing_key: str = Field(default_factory=secrets.token_urlsafe)

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+asyncpg",
            username="booking",
            password=self.postgres_password,
            host=self.postgres_host,
            database="booking",
        )


settings = Settings()
