from __future__ import annotations

from datetime import datetime, timedelta
import httpx
from pydantic import ValidationError

from app.core.config import Settings, settings as default_settings
from app.domain.analyzer import SECONDS_PER_DAY
from app.schemas.datalab import (
    DataLabStatusResponse,
    DataLabWorld,
)
from app.schemas.observation import ObservationInput


class DataLabClientError(Exception):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


class DataLabClient:
    def __init__(
        self,
        *,
        cfg: Settings | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.cfg = cfg or default_settings
        self._transport = transport

    def get_status(self) -> DataLabStatusResponse:
        base_ok = bool(self.cfg.datalab_base_url and self.cfg.datalab_base_url.strip())
        key_ok = bool(
            self.cfg.datalab_read_key
            and self.cfg.datalab_read_key.get_secret_value().strip()
        )
        configured = base_ok and key_ok
        reason: str | None = None
        if not base_ok and not key_ok:
            reason = "GAMEOPS_DATALAB_BASE_URL 및 GAMEOPS_DATALAB_READ_KEY가 미설정 상태입니다."
        elif not base_ok:
            reason = "GAMEOPS_DATALAB_BASE_URL이 설정되지 않았습니다."
        elif not key_ok:
            reason = "GAMEOPS_DATALAB_READ_KEY(읽기 전용 키)가 설정되지 않았습니다."
        return DataLabStatusResponse(
            configured=configured,
            base_url_configured=base_ok,
            read_key_configured=key_ok,
            reason=reason,
        )

    def _require_config(self) -> tuple[str, str]:
        status = self.get_status()
        if not status.configured:
            raise DataLabClientError(
                503,
                "not_configured",
                status.reason or "game-data-lab 읽기 커넥터가 설정되지 않았습니다.",
            )
        assert self.cfg.datalab_base_url is not None
        assert self.cfg.datalab_read_key is not None
        return (
            self.cfg.datalab_base_url.strip().rstrip("/"),
            self.cfg.datalab_read_key.get_secret_value().strip(),
        )

    def _request_json(
        self, path: str, params: dict[str, int | str] | None = None
    ):
        base_url, read_key = self._require_config()
        url = f"{base_url}{path}"
        headers = {"Authorization": f"Bearer {read_key}"}

        try:
            with httpx.Client(
                timeout=self.cfg.datalab_timeout_seconds,
                transport=self._transport,
            ) as client:
                resp = client.get(url, headers=headers, params=params)
        except httpx.TimeoutException as exc:
            raise DataLabClientError(
                504,
                "timeout",
                "game-data-lab 응답 시간이 초과되었습니다.",
            ) from exc
        except httpx.HTTPError as exc:
            raise DataLabClientError(
                502,
                "upstream_error",
                f"game-data-lab 서버에 연결할 수 없습니다({exc.__class__.__name__}).",
            ) from exc

        if resp.status_code in (401, 403):
            raise DataLabClientError(
                502,
                "auth_failed",
                "game-data-lab 읽기 키 인증에 실패했습니다(HTTP 401/403). 관리 키가 아닌 읽기 키를 확인하세요.",
            )
        if resp.status_code == 404:
            raise DataLabClientError(
                404,
                "world_not_found",
                "요청한 game-data-lab world를 찾을 수 없습니다.",
            )
        if resp.status_code == 400:
            detail_msg = "요청한 기간 또는 이벤트 수가 game-data-lab 허용 상한(최대 31일 / 100,000건)을 초과했습니다."
            try:
                body = resp.json()
                if isinstance(body.get("detail"), str):
                    detail_msg = f"범위 초과: {body['detail']}"
            except Exception:
                pass
            raise DataLabClientError(400, "range_exceeded", detail_msg)
        if resp.status_code >= 500:
            raise DataLabClientError(
                502,
                "upstream_error",
                f"game-data-lab 서버 오류가 발생했습니다(HTTP {resp.status_code}).",
            )
        if resp.status_code != 200:
            raise DataLabClientError(
                502,
                "upstream_error",
                f"예기치 않은 game-data-lab 응답 코드입니다(HTTP {resp.status_code}).",
            )

        try:
            return resp.json()
        except ValueError as exc:
            raise DataLabClientError(
                502,
                "format_mismatch",
                "game-data-lab 응답이 유효한 JSON 형식이 아닙니다.",
            ) from exc

    def list_worlds(self) -> list[DataLabWorld]:
        raw = self._request_json("/api/v1/worlds")
        items = raw.get("worlds") if isinstance(raw, dict) else raw
        if not isinstance(items, list):
            raise DataLabClientError(
                502,
                "format_mismatch",
                "game-data-lab /worlds 응답 형식이 계약과 일치하지 않습니다.",
            )
        try:
            return [DataLabWorld.model_validate(item) for item in items]
        except ValidationError as exc:
            raise DataLabClientError(
                502,
                "format_mismatch",
                "game-data-lab /worlds 응답에 허용되지 않은 필드가 있거나 필수 필드가 누락되었습니다.",
            ) from exc

    def fetch_observations(
        self,
        *,
        world: DataLabWorld,
        from_day: int,
        to_day: int,
    ) -> ObservationInput:
        if world.next_day_index == 0:
            raise DataLabClientError(400, "range_exceeded", "아직 생성된 일자가 없습니다.")
        if to_day < from_day or from_day < 0:
            raise DataLabClientError(
                400,
                "range_exceeded",
                "종료 일자(to_day)는 시작 일자(from_day)보다 크거나 같아야 합니다.",
            )
        if (to_day - from_day + 1) > 31:
            raise DataLabClientError(
                400,
                "range_exceeded",
                "조회 기간은 최대 31일을 초과할 수 없습니다.",
            )
        if to_day >= world.next_day_index:
            raise DataLabClientError(
                400,
                "range_exceeded",
                "종료 일자가 마지막으로 생성된 일자를 초과했습니다.",
            )

        world_id = world.world_id
        raw = self._request_json(
            f"/api/v1/worlds/{world_id}/observations",
            params={"from_day": from_day, "to_day": to_day},
        )
        if not isinstance(raw, dict):
            raise DataLabClientError(
                502,
                "format_mismatch",
                "game-data-lab /observations 응답이 JSON 객체가 아닙니다.",
            )
        try:
            obs = ObservationInput.model_validate(raw)
        except ValidationError as exc:
            raise DataLabClientError(
                502,
                "format_mismatch",
                f"game-data-lab /observations 응답이 portfolio-observations-1 계약과 불일치합니다: {exc.error_count()}건 오류",
            ) from exc

        expected_epoch = (
            datetime.fromisoformat(world.epoch_start_utc) + timedelta(days=from_day)
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
        expected_ticks = (to_day - from_day + 1) * SECONDS_PER_DAY
        if (
            obs.source != "synthetic"
            or obs.epoch_start_utc != expected_epoch
            or obs.until_tick != expected_ticks
            or len(obs.events) > 100_000
        ):
            raise DataLabClientError(
                502,
                "format_mismatch",
                "game-data-lab 응답의 출처, 관측 기간 또는 이벤트 수가 조회 계약과 일치하지 않습니다.",
            )

        if not obs.dataset_label:
            obs = obs.model_copy(
                update={
                    "dataset_label": f"game-data-lab · {world_id} (Day {from_day}..{to_day})"
                }
            )
        return obs

    def _fetch_cursor_items(
        self,
        path: str,
        *,
        max_pages: int = 5,
        limit: int = 1000,
    ) -> tuple[list[dict], bool]:
        items: list[dict] = []
        after = ""
        truncated = False
        for _ in range(max_pages):
            params: dict[str, int | str] = {"limit": limit}
            if after:
                params["after"] = after
            raw = self._request_json(path, params=params)
            if not isinstance(raw, dict) or not isinstance(raw.get("items"), list):
                raise DataLabClientError(
                    502,
                    "format_mismatch",
                    f"game-data-lab {path} 응답 형식이 커서 계약과 다릅니다.",
                )
            items.extend(raw["items"])
            if not raw.get("has_more"):
                break
            next_after = raw.get("next_after")
            if not next_after:
                break
            after = str(next_after)
        else:
            truncated = True
        return items, truncated

    def fetch_world_trend_bundle(
        self, *, world_id: str, days: int = 14
    ):
        from app.domain.trends import TrendRawBundle

        worlds = self.list_worlds()
        world = next((w for w in worlds if w.world_id == world_id), None)
        if world is None:
            raise DataLabClientError(
                404,
                "world_not_found",
                f"game-data-lab에서 world '{world_id}'를 찾을 수 없습니다.",
            )
        if world.next_day_index == 0:
            return TrendRawBundle(
                source_type="datalab",
                source_id=world.world_id,
                world_name=world.name,
                epoch_start_utc=world.epoch_start_utc,
                daily_metrics=[],
                extra_warnings=["아직 생성된 일자(day)가 없는 world입니다."],
            )

        to_day = world.next_day_index - 1
        from_day = max(0, to_day - max(1, min(days, 31)) + 1)

        daily_raw = self._request_json(
            f"/api/v1/worlds/{world.world_id}/metrics/daily",
            params={"from_day": from_day, "to_day": to_day},
        )
        if not isinstance(daily_raw, dict) or not isinstance(
            daily_raw.get("metrics"), list
        ):
            raise DataLabClientError(
                502,
                "format_mismatch",
                "game-data-lab /metrics/daily 응답 형식이 계약과 일치하지 않습니다.",
            )

        warnings: list[str] = []

        def _safe_domain_fetch(endpoint: str, label: str) -> list[dict]:
            try:
                rows, truncated = self._fetch_cursor_items(
                    f"/api/v1/worlds/{world.world_id}/{endpoint}"
                )
                if truncated:
                    warnings.append(
                        f"{label} 기록이 5,000건을 초과해 일부만 조회되었습니다(부분 집계 주의)."
                    )
                return rows
            except DataLabClientError as exc:
                warnings.append(
                    f"{label} 조회 중 오류가 발생해 해당 자료를 비워두었습니다({exc.code})."
                )
                return []

        stage_attempts = [
            row
            for row in _safe_domain_fetch("stage-attempts", "스테이지 시도")
            if from_day <= int(row.get("day_index", -1)) <= to_day
        ]
        purchases = [
            row
            for row in _safe_domain_fetch("purchases", "결제 기록")
            if from_day <= int(row.get("day_index", -1)) <= to_day
        ]
        liveops_events = _safe_domain_fetch("liveops-events", "라이브옵스 이벤트")
        patches = _safe_domain_fetch("patches", "패치 목록")

        return TrendRawBundle(
            source_type="datalab",
            source_id=world.world_id,
            world_name=world.name,
            epoch_start_utc=world.epoch_start_utc,
            daily_metrics=daily_raw["metrics"],
            stage_attempts=stage_attempts,
            purchases=purchases,
            liveops_events=liveops_events,
            patches=patches,
            extra_warnings=warnings,
        )
