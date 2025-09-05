import secrets
import warnings
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import (
    AnyUrl,
    Field,
    NatsDsn,
    computed_field,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Use top level .env file (one level above ./backend/)
        env_file=".env",
        env_ignore_empty=True,
        extra="ignore",
        case_sensitive=False,
    )

    ENVIRONMENT: Literal["local", "staging", "production"] = "local"

    DEFAULT_SPEECH_TEXT: str = "Оповещение от системы безопасности"
    TG_SESSION_FILE: str = "data/my_voip_app"
    TG_API_ID: int
    TG_API_HASH: str
    TG_TEST_USER_ID: str

    NATS_SERVER: str
    NATS_PORT: int = 4222
    NATS_USER: str
    NATS_PASSWORD: str
    NATS_TLS_HANDSHAKE_FIRST: bool = False

    AUDIO_FILE_PATH: Path = "data/audio.mp3"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def NATS_URI(self) -> NatsDsn:
        return NatsDsn(
            f"nats://{self.NATS_USER}:{self.NATS_PASSWORD}@{self.NATS_SERVER}:{self.NATS_PORT}"
        )


settings = Settings()  # type: ignore
