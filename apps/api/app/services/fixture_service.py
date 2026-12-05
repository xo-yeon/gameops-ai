import json
from pathlib import Path

from app.core.config import settings
from app.schemas.observation import ObservationInput
from app.schemas.report import FixtureSummary

SECONDS_PER_DAY = 86400


class FixtureService:
    def __init__(self, foundation_dir: Path | None = None) -> None:
        self.foundation_dir = foundation_dir or settings.foundation_dir

    def _fixture_paths(self) -> dict[str, Path]:
        paths: dict[str, Path] = {}
        fixtures_dir = self.foundation_dir / "fixtures"
        if fixtures_dir.exists():
            for p in sorted(fixtures_dir.glob("*.json")):
                paths[p.stem] = p
        example_path = self.foundation_dir / "example_input.json"
        if example_path.exists():
            paths["example_input"] = example_path
        return paths

    def list_fixtures(self) -> list[FixtureSummary]:
        items: list[FixtureSummary] = []
        for fid, path in self._fixture_paths().items():
            raw = json.loads(path.read_text(encoding="utf-8"))
            obs = ObservationInput.model_validate(raw)
            items.append(
                FixtureSummary(
                    fixture_id=fid,
                    filename=path.name,
                    dataset_label=obs.dataset_label or path.stem,
                    source=obs.source,
                    event_count=len(obs.events),
                    completed_utc_days=obs.until_tick // SECONDS_PER_DAY,
                    has_partial_day=(obs.until_tick % SECONDS_PER_DAY) != 0,
                )
            )
        return items

    def get_fixture(self, fixture_id: str) -> ObservationInput | None:
        path = self._fixture_paths().get(fixture_id)
        if path is None:
            return None
        raw = json.loads(path.read_text(encoding="utf-8"))
        return ObservationInput.model_validate(raw)
