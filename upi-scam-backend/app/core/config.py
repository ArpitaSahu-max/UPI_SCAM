"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the UPI Scam-Warning Companion backend."""

    app_name: str = "UPI Scam-Warning Companion"
    app_env: str = "development"
    debug: bool = False
    max_content_length: int = Field(default=10000, ge=100, le=100000)
    max_request_bytes: int = Field(default=32768, ge=1024, le=1048576)
    rate_limit_per_minute: int = Field(default=60, ge=1, le=10000)

    # Comma-separated list of allowed CORS origins.
    # In production, set this to your exact frontend origin(s).
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Comma-separated list of shortened URL hostnames flagged as suspicious signals.
    shortened_url_hosts: str = (
        "bit.ly,tinyurl.com,t.co,goo.gl,ow.ly,is.gd,buff.ly,rb.gy,cutt.ly,shorturl.at,tiny.cc"
    )

    # Comma-separated SHA-256 hex hashes of normalized Indian mobile numbers (+91XXXXXXXXXX).
    # Raw phone numbers are never stored or logged.
    phone_spam_blocklist_hashes: str = ""

    # Optional external phone-reputation API settings.
    phone_reputation_api_url: str = ""
    phone_reputation_api_key: str = ""
    phone_reputation_timeout_seconds: float = Field(default=3.0, gt=0.5, le=15.0)

    # Optional AI / ML provider settings.
    # Leave ai_api_key empty to run deterministically with rules only.
    ai_provider: str = "openai_compatible"
    ai_api_key: str = ""
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4o-mini"
    ai_timeout_seconds: float = Field(default=5.0, gt=0.5, le=30.0)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        """Return parsed list of non-empty CORS origins."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def shortened_url_host_set(self) -> set[str]:
        """Return normalized set of configured shortened URL hosts."""
        return {
            host.strip().lower()
            for host in self.shortened_url_hosts.split(",")
            if host.strip()
        }

    @property
    def phone_spam_hash_set(self) -> set[str]:
        """Return normalized lowercase SHA-256 hex hashes from PHONE_SPAM_BLOCKLIST_HASHES."""
        return {
            h.strip().lower()
            for h in self.phone_spam_blocklist_hashes.split(",")
            if h.strip()
        }

    @property
    def phone_reputation_enabled(self) -> bool:
        """Return True when an external phone-reputation API URL is configured."""
        return bool(self.phone_reputation_api_url and self.phone_reputation_api_url.strip())

    @property
    def ai_enabled(self) -> bool:
        """Return True when an AI API key is configured."""
        return bool(self.ai_api_key and self.ai_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
