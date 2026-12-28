from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    app_env: str = "development"
    app_name: str = "LUMI Academy"
    database_url: str = "postgresql+asyncpg://lumi:lumi_local_dev@localhost:5433/lumi_academy"
    frontend_origin: str = ""
    telegram_bot_token: str = ""
    telegram_initdata_max_age_seconds: int = 86400
    session_ttl_seconds: int = 604800

    def model_post_init(self, _) -> None:
        url = self.database_url
        if url.startswith("postgres://"):
            url = "postgresql://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            url = "postgresql+asyncpg://" + url[len("postgresql://") :]
        parts = urlsplit(url)
        query = [(key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True) if key != "channel_binding"]
        query = [("ssl" if key == "sslmode" else key, value) for key, value in query]
        self.database_url = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
