from fastapi import APIRouter, HTTPException

from app.schemas.observation import ObservationInput
from app.schemas.report import FixtureSummary
from app.services.fixture_service import FixtureService

router = APIRouter(prefix="/fixtures", tags=["fixtures"])


@router.get("", response_model=list[FixtureSummary])
def list_fixtures() -> list[FixtureSummary]:
    return FixtureService().list_fixtures()


@router.get("/{fixture_id}", response_model=ObservationInput)
def get_fixture(fixture_id: str) -> ObservationInput:
    obs = FixtureService().get_fixture(fixture_id)
    if obs is None:
        raise HTTPException(status_code=404, detail=f"Fixture '{fixture_id}' not found")
    return obs
