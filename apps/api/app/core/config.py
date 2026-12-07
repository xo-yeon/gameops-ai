from pathlib import Path
from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

API_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_SQLITE_PATH = REPO_ROOT / ".local" / "gameops.sqlite"
DEFAULT_GRAPH_SQLITE_PATH = REPO_ROOT / ".local" / "gameops-graph.sqlite"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="GAMEOPS_",
        env_file=(REPO_ROOT / ".env", API_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "GameOps AI API"
    app_version: str = "0.2.0"
    engine_version: str = "gameops-engine-0.1.0"
    env: str = "development"
    database_url: str = f"sqlite:///{DEFAULT_SQLITE_PATH}"
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    foundation_dir: Path = REPO_ROOT / "foundation"

    # Stage C: Claude AI Briefing (disabled by default)
    ai_enabled: bool = False
    ai_provider: str = "anthropic"
    ai_model: str = "claude-sonnet-5-5"
    ai_prompt_version: str = "briefing-v1"
    ai_monthly_cap_krw: float = 10000.0
    usd_krw_rate: float = 1600.0
    ai_input_usd_per_mtok: float = 2.0
    ai_output_usd_per_mtok: float = 10.0
    ai_max_tokens: int = 4000
    ai_timeout_seconds: float = 45.0
    anthropic_api_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("ANTHROPIC_API_KEY", "GAMEOPS_ANTHROPIC_API_KEY"),
    )

    # Stage D: game-data-lab Read Connector (read-only key)
    datalab_base_url: str | None = None
    datalab_read_key: SecretStr | None = None
    datalab_timeout_seconds: float = 15.0

    # Stage 1: LangGraph ops run workflow & Mock Ops API
    graph_checkpoint_path: str = str(DEFAULT_GRAPH_SQLITE_PATH)
    mockops_fail_first_n: int = 0


settings = Settings()
