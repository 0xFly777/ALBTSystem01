import os
import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

APP_NAME = "ALBTSystem"
APP_VERSION = "1.0.0"
HOST = "127.0.0.1"
PORT = 9058
REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = REPO_ROOT / "frontend" / "dist"
DATA_FOLDERS = ("config", "database", "market_data", "strategies", "ai_memory", "logs", "backups", "exports")

Language = Literal["zh-CN", "en"]
AIOutputLanguage = Literal["follow", "zh-CN", "en"]
Appearance = Literal["system", "light", "dark"]


class SettingsPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # PATCH serializes only fields the caller supplied.
    language: Language = "en"
    ai_output_language: AIOutputLanguage = "follow"
    appearance: Appearance = "system"


class Settings(BaseModel):
    language: Language | None = None
    ai_output_language: AIOutputLanguage = "follow"
    appearance: Appearance = "system"


class SafetyStatus(BaseModel):
    mode: Literal["PAPER"] = "PAPER"
    live_enabled: Literal[False] = False
    auto_execution_enabled: Literal[False] = False
    exchange_connections: tuple[()] = ()
    ai_provider: Literal["not_configured"] = "not_configured"
    credentials: Literal["not_configured"] = "not_configured"


def resolve_data_dir() -> Path:
    override = os.environ.get("ALBT_DATA_DIR")
    if override:
        return validate_data_dir(Path(override).expanduser())

    if sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA")
        root = Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local"
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support"
    else:
        xdg_data_home = os.environ.get("XDG_DATA_HOME")
        root = Path(xdg_data_home) if xdg_data_home else Path.home() / ".local" / "share"
    return validate_data_dir(root / APP_NAME)


def validate_data_dir(data_dir: Path) -> Path:
    resolved = data_dir.resolve()
    if resolved.is_relative_to(REPO_ROOT):
        raise ValueError("ALBT_DATA_DIR must be outside the source repository")
    return resolved
