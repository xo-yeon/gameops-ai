from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DataLabWorld(StrictModel):
    world_id: str
    name: str
    epoch_start_utc: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
    next_day_index: int = Field(ge=0)

    @field_validator("epoch_start_utc")
    @classmethod
    def validate_epoch_start_utc(cls, value: str) -> str:
        datetime.fromisoformat(value)
        return value


class DataLabStatusResponse(StrictModel):
    configured: bool
    base_url_configured: bool
    read_key_configured: bool
    reason: str | None = None


class DataLabWorldsResponse(StrictModel):
    worlds: list[DataLabWorld]


class DataLabAnalyzeRequest(StrictModel):
    world_id: str = Field(min_length=1, max_length=64)
    from_day: int | None = Field(default=None, ge=0)
    to_day: int | None = Field(default=None, ge=0)
    default_days: int = Field(default=14, ge=1, le=31)
