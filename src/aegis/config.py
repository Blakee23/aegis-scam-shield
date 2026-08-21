"""Environment-driven application configuration."""

from dataclasses import dataclass
import os
from pathlib import Path


def _load_dotenv(path: Path) -> None:
    """Load a small, dependency-free subset of dotenv syntax."""
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


@dataclass(frozen=True)
class Settings:
    provider: str = "template"
    openai_api_key: str = ""
    openai_model: str = "gpt-5.4-nano"
    openai_base_url: str = "https://api.openai.com/v1"
    vllm_base_url: str = "http://127.0.0.1:8000/v1"
    vllm_model: str = "Qwen/Qwen2.5-7B-Instruct"
    vllm_api_key: str = "local"
    host: str = "127.0.0.1"
    port: int = 8080
    database_path: str = "data/aegis.db"

    @classmethod
    def from_env(cls, root: Path | None = None) -> "Settings":
        root = root or Path.cwd()
        _load_dotenv(root / ".env")
        return cls(
            provider=os.getenv("AEGIS_PROVIDER", "template").lower().strip(),
            openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
            openai_model=os.getenv("AEGIS_OPENAI_MODEL", "gpt-5.4-nano").strip(),
            openai_base_url=os.getenv("AEGIS_OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
            vllm_base_url=os.getenv("AEGIS_VLLM_BASE_URL", "http://127.0.0.1:8000/v1").rstrip("/"),
            vllm_model=os.getenv("AEGIS_VLLM_MODEL", "Qwen/Qwen2.5-7B-Instruct").strip(),
            vllm_api_key=os.getenv("AEGIS_VLLM_API_KEY", "local").strip(),
            host=os.getenv("AEGIS_HOST", "127.0.0.1").strip(),
            port=int(os.getenv("AEGIS_PORT", "8080")),
            database_path=os.getenv("AEGIS_DATABASE", "data/aegis.db").strip(),
        )
