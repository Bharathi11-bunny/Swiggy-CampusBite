"""Environment-based configuration for Swiggy CampusBite backend."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))
    database_path: Path = (
        Path(os.getenv("DATABASE_PATH", "campusbite.db"))
        if os.path.isabs(os.getenv("DATABASE_PATH", "campusbite.db"))
        else BACKEND_DIR / os.getenv("DATABASE_PATH", "campusbite.db")
    )
    cors_origins: str = os.getenv("CORS_ORIGINS", "*")

    # Gemini AI (backend-only — never exposed to mobile frontend)
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

    # Official Swiggy Food MCP (Streamable HTTP JSON-RPC 2.0 + OAuth 2.1 PKCE)
    swiggy_mcp_enabled: bool = _parse_bool(os.getenv("SWIGGY_MCP_ENABLED"), False)
    swiggy_mcp_food_url: str = os.getenv(
        "SWIGGY_MCP_FOOD_URL", "https://mcp.swiggy.com/food"
    ).strip()
    swiggy_mcp_access_token: str = os.getenv("SWIGGY_MCP_ACCESS_TOKEN", "").strip()
    swiggy_mcp_timeout_seconds: float = float(
        os.getenv("SWIGGY_MCP_TIMEOUT_SECONDS", "12")
    )

    @property
    def cors_origin_list(self) -> list[str]:
        raw = self.cors_origins.strip()
        if raw == "*" or not raw:
            return ["*"]
        return [origin.strip() for origin in raw.split(",") if origin.strip()]

    @property
    def gemini_configured(self) -> bool:
        return bool(
            self.gemini_api_key
            and "your_" not in self.gemini_api_key.lower()
            and len(self.gemini_api_key) > 10
        )

    @property
    def swiggy_mcp_active(self) -> bool:
        return self.swiggy_mcp_enabled and bool(self.swiggy_mcp_access_token)


settings = Settings()
