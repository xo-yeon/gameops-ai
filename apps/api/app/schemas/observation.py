from datetime import datetime, timedelta
from typing import Annotated, Literal, Union
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

MAX_VIRTUAL_TICK = 3650 * 86400  # 10 years upper bound to prevent datetime overflow


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ObservationUser(StrictModel):
    user_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    segment: str = Field(min_length=1, max_length=40)


class ObservationAnnotation(StrictModel):
    annotation_id: str = Field(min_length=1, max_length=64)
    type: Literal["patch", "event", "maintenance"]
    virtual_tick: int = Field(ge=0, le=MAX_VIRTUAL_TICK)
    label: str = Field(min_length=1, max_length=160)
    game_version: str | None = Field(default=None, min_length=1, max_length=40)


class SessionStartedPayload(StrictModel):
    session_id: str = Field(min_length=1, max_length=64)


class CurrencyChangedPayload(StrictModel):
    transaction_id: str = Field(min_length=1, max_length=64)
    currency: str = Field(min_length=1, max_length=32)
    delta: float
    balance_after: float
    source: str = Field(min_length=1, max_length=64)


class SessionStartedEvent(StrictModel):
    event_id: str = Field(min_length=1, max_length=64)
    event_type: Literal["session_started"]
    virtual_tick: int = Field(ge=0, le=MAX_VIRTUAL_TICK)
    user_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    game_version: str = Field(min_length=1, max_length=40)
    payload: SessionStartedPayload


class CurrencyChangedEvent(StrictModel):
    event_id: str = Field(min_length=1, max_length=64)
    event_type: Literal["currency_changed"]
    virtual_tick: int = Field(ge=0, le=MAX_VIRTUAL_TICK)
    user_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    game_version: str = Field(min_length=1, max_length=40)
    payload: CurrencyChangedPayload


ObservationEvent = Annotated[
    Union[SessionStartedEvent, CurrencyChangedEvent],
    Field(discriminator="event_type"),
]


class ObservationInput(StrictModel):
    schema_version: Literal["portfolio-observations-1"]
    source: Literal["synthetic", "approved_readonly"]
    dataset_label: str | None = Field(default=None, min_length=1, max_length=120)
    epoch_start_utc: str | None = Field(
        default=None,
        pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$",
    )
    until_tick: int = Field(ge=0, le=MAX_VIRTUAL_TICK)
    users: list[ObservationUser]
    annotations: list[ObservationAnnotation] = Field(default_factory=list)
    events: list[ObservationEvent]

    @field_validator("epoch_start_utc")
    @classmethod
    def validate_epoch_start_utc(cls, value: str | None) -> str | None:
        if value is not None:
            dt = datetime.fromisoformat(value)
            if dt.year < 1970 or dt.year > 2100:
                raise ValueError("epoch_start_utc year must be between 1970 and 2100")
            # Ensure epoch + MAX_VIRTUAL_TICK stays valid
            _ = dt + timedelta(seconds=MAX_VIRTUAL_TICK)
        return value

    @model_validator(mode="after")
    def validate_event_uniqueness(self) -> "ObservationInput":
        seen_ids: set[str] = set()
        for ev in self.events:
            if ev.event_id in seen_ids:
                raise ValueError(f"Duplicate event_id detected: {ev.event_id}")
            seen_ids.add(ev.event_id)
        return self
