from __future__ import annotations

import json
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import Settings, settings as default_settings
from app.db.models import AiFeatureCacheRow
from app.domain.briefing import (
    calculate_cost_usd_krw,
    estimate_max_reservation_usd_krw,
)
from app.domain.trends import (
    TREND_BRIEFING_JSON_SCHEMA,
    TREND_PROMPT_VERSION,
    TREND_SYSTEM_PROMPT,
    TrendVerificationError,
    build_trend_snapshot,
    build_trend_user_prompt,
    get_synthetic_trend_bundle,
    list_synthetic_trend_presets,
    render_trend_briefing_placeholders,
    verify_trend_briefing,
)
from app.repositories.ai_repository import (
    AiRepository,
    BriefingInProgressError,
    BudgetExceededError,
)
from app.schemas.trends import (
    TrendBriefingContent,
    TrendBriefingMetadata,
    TrendSnapshot,
    TrendSnapshotResponse,
    TrendSourceItem,
    TrendSourcesResponse,
)
from app.services.ai_provider import (
    AnthropicBriefingProvider,
    BriefingProvider,
    ProviderCallError,
    ProviderTimeoutError,
)
from app.services.ai_service import AiBriefingService, AiServiceError
from app.services.datalab_client import DataLabClient, DataLabClientError

FEATURE_TREND_BRIEFING = "trend_briefing"


class TrendService:
    def __init__(
        self,
        db: Session,
        *,
        cfg: Settings | None = None,
        provider: BriefingProvider | None = None,
        datalab_client: DataLabClient | None = None,
    ) -> None:
        self.db = db
        self.cfg = cfg or default_settings
        self.ai_repo = AiRepository(db)
        self.ai_service = AiBriefingService(db, cfg=self.cfg, provider=provider)
        self._provider = provider
        self._datalab = datalab_client or DataLabClient(cfg=self.cfg)

    def list_sources(self) -> TrendSourcesResponse:
        presets = list_synthetic_trend_presets()
        status = self._datalab.get_status()
        if not status.configured:
            return TrendSourcesResponse(
                synthetic_presets=presets,
                datalab_configured=False,
                datalab_worlds=[],
                datalab_error=None,
            )
        try:
            worlds = self._datalab.list_worlds()
            return TrendSourcesResponse(
                synthetic_presets=presets,
                datalab_configured=True,
                datalab_worlds=[
                    TrendSourceItem(
                        source_type="datalab",
                        source_id=w.world_id,
                        name=f"{w.name} ({w.world_id})",
                        description=f"시작일 {w.epoch_start_utc[:10]} · 생성 {w.next_day_index}일",
                        available_days=w.next_day_index,
                    )
                    for w in worlds
                ],
                datalab_error=None,
            )
        except DataLabClientError as exc:
            return TrendSourcesResponse(
                synthetic_presets=presets,
                datalab_configured=True,
                datalab_worlds=[],
                datalab_error=exc.message,
            )

    def load_snapshot(
        self, *, source_type: str, source_id: str, days: int = 14
    ) -> TrendSnapshot:
        if source_type == "synthetic":
            bundle = get_synthetic_trend_bundle(source_id)
            if bundle is None:
                raise AiServiceError(
                    404,
                    "source_not_found",
                    f"합성 동향 예시 '{source_id}'를 찾을 수 없습니다.",
                )
            if days < len(bundle.daily_metrics):
                cutoff = len(bundle.daily_metrics) - days
                min_day = bundle.daily_metrics[cutoff]["day_index"]
                bundle.daily_metrics = bundle.daily_metrics[cutoff:]
                bundle.stage_attempts = [
                    r for r in bundle.stage_attempts if r["day_index"] >= min_day
                ]
                bundle.purchases = [
                    r for r in bundle.purchases if r["day_index"] >= min_day
                ]
            return build_trend_snapshot(bundle)

        if source_type == "datalab":
            try:
                bundle = self._datalab.fetch_world_trend_bundle(
                    world_id=source_id, days=days
                )
            except DataLabClientError as exc:
                raise AiServiceError(exc.status_code, exc.code, exc.message) from exc
            return build_trend_snapshot(bundle)

        raise AiServiceError(
            400, "invalid_source_type", f"지원하지 않는 source_type: {source_type}"
        )

    def _to_response(
        self,
        snapshot: TrendSnapshot,
        cache_row: AiFeatureCacheRow | None,
        *,
        reused: bool,
    ) -> TrendSnapshotResponse:
        if cache_row is None:
            return TrendSnapshotResponse(
                snapshot=snapshot,
                briefing=None,
                metadata=None,
                ai_status=self.ai_service.get_status(),
            )
        return TrendSnapshotResponse(
            snapshot=snapshot,
            briefing=TrendBriefingContent.model_validate_json(cache_row.content_json),
            metadata=TrendBriefingMetadata(
                snapshot_id=cache_row.target_id,
                provider=cache_row.provider,
                model=cache_row.model,
                prompt_version=cache_row.prompt_version,
                input_tokens=cache_row.input_tokens,
                output_tokens=cache_row.output_tokens,
                estimated_usd=cache_row.estimated_usd,
                estimated_krw=cache_row.estimated_krw,
                usd_krw_rate=cache_row.usd_krw_rate,
                cached=reused,
                created_at_utc=cache_row.created_at_utc,
                is_estimate=True,
            ),
            ai_status=self.ai_service.get_status(),
        )

    def get_snapshot_with_cache(
        self, *, source_type: str, source_id: str, days: int = 14
    ) -> TrendSnapshotResponse:
        snapshot = self.load_snapshot(
            source_type=source_type, source_id=source_id, days=days
        )
        cached = self.ai_repo.get_feature_cache(
            feature_type=FEATURE_TREND_BRIEFING,
            target_id=snapshot.snapshot_id,
            model=self.cfg.ai_model,
            prompt_version=TREND_PROMPT_VERSION,
        )
        return self._to_response(snapshot, cached, reused=True)

    def _resolve_provider(self) -> BriefingProvider:
        if self._provider is not None:
            return self._provider
        if (
            self.cfg.anthropic_api_key is None
            or not self.cfg.anthropic_api_key.get_secret_value().strip()
        ):
            raise AiServiceError(
                503, "ai_key_missing", "ANTHROPIC_API_KEY가 설정되어 있지 않습니다."
            )
        return AnthropicBriefingProvider(
            api_key=self.cfg.anthropic_api_key.get_secret_value().strip(),
            timeout_seconds=self.cfg.ai_timeout_seconds,
        )

    def generate_trend_briefing(
        self, *, source_type: str, source_id: str, days: int = 14
    ) -> TrendSnapshotResponse:
        snapshot = self.load_snapshot(
            source_type=source_type, source_id=source_id, days=days
        )

        # 1. Cache first
        cached = self.ai_repo.get_feature_cache(
            feature_type=FEATURE_TREND_BRIEFING,
            target_id=snapshot.snapshot_id,
            model=self.cfg.ai_model,
            prompt_version=TREND_PROMPT_VERSION,
        )
        if cached is not None:
            return self._to_response(snapshot, cached, reused=True)

        # 2. Check AI enabled + key
        if not self.cfg.ai_enabled:
            raise AiServiceError(
                503,
                "ai_disabled",
                "AI 요약이 비활성화되어 있습니다(GAMEOPS_AI_ENABLED=false).",
            )
        status = self.ai_service.get_status()
        if not status.key_configured:
            raise AiServiceError(
                503, "ai_key_missing", "ANTHROPIC_API_KEY가 설정되어 있지 않습니다."
            )

        provider = self._resolve_provider()
        user_prompt = build_trend_user_prompt(snapshot)
        reserved_usd, reserved_krw = estimate_max_reservation_usd_krw(
            TREND_SYSTEM_PROMPT,
            user_prompt,
            max_tokens=self.cfg.ai_max_tokens,
            input_usd_per_mtok=self.cfg.ai_input_usd_per_mtok,
            output_usd_per_mtok=self.cfg.ai_output_usd_per_mtok,
            usd_krw_rate=self.cfg.usd_krw_rate,
        )

        # 3. Atomic shared monthly budget reservation (5,000 KRW cap across all features)
        try:
            ledger = self.ai_repo.reserve_feature_call(
                feature_type=FEATURE_TREND_BRIEFING,
                target_id=snapshot.snapshot_id,
                provider=provider.provider_name,
                model=self.cfg.ai_model,
                prompt_version=TREND_PROMPT_VERSION,
                reserved_usd=reserved_usd,
                reserved_krw=reserved_krw,
                usd_krw_rate=self.cfg.usd_krw_rate,
                monthly_cap_krw=self.cfg.ai_monthly_cap_krw,
            )
        except BudgetExceededError as exc:
            raise AiServiceError(429, "budget_exceeded", str(exc)) from exc
        except BriefingInProgressError as exc:
            raise AiServiceError(
                409,
                "briefing_in_progress",
                "동일한 동향 요약 요청이 진행 중입니다. 잠시 후 다시 조회하세요.",
            ) from exc
        if isinstance(ledger, AiFeatureCacheRow):
            return self._to_response(snapshot, ledger, reused=True)

        # 4. Call provider (no fallback, max_retries=0)
        try:
            result = provider.generate_briefing(
                model=self.cfg.ai_model,
                system_prompt=TREND_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                json_schema=TREND_BRIEFING_JSON_SCHEMA,
                max_tokens=self.cfg.ai_max_tokens,
                effort="low",
            )
        except ProviderTimeoutError as exc:
            self.ai_repo.finalize_ledger_call(
                ledger.id, status="timeout", error_code="provider_timeout"
            )
            raise AiServiceError(
                504,
                "provider_timeout",
                "AI 동향 요약 요청이 시간 초과되었습니다(안전상 예약액 유지).",
            ) from exc
        except ProviderCallError as exc:
            self.ai_repo.finalize_ledger_call(
                ledger.id, status="failed", error_code="provider_error"
            )
            raise AiServiceError(
                502, "provider_error", "AI 모델 호출 중 오류가 발생했습니다."
            ) from exc
        except Exception as exc:
            self.ai_repo.finalize_ledger_call(
                ledger.id, status="failed", error_code="unexpected_error"
            )
            raise AiServiceError(
                502, "unexpected_error", "AI 동향 요약 중 예기치 않은 오류가 발생했습니다."
            ) from exc

        actual_usd: float | None = None
        actual_krw: float | None = None
        if result.input_tokens is not None and result.output_tokens is not None:
            actual_usd, actual_krw = calculate_cost_usd_krw(
                result.input_tokens,
                result.output_tokens,
                input_usd_per_mtok=self.cfg.ai_input_usd_per_mtok,
                output_usd_per_mtok=self.cfg.ai_output_usd_per_mtok,
                usd_krw_rate=self.cfg.usd_krw_rate,
            )

        if result.stop_reason in ("refusal", "max_tokens"):
            self.ai_repo.finalize_ledger_call(
                ledger.id,
                status=result.stop_reason,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                actual_usd=actual_usd,
                actual_krw=actual_krw,
                error_code=f"stop_reason_{result.stop_reason}",
            )
            raise AiServiceError(
                422,
                f"stop_reason_{result.stop_reason}",
                f"모델 응답이 중단되었습니다(stop_reason={result.stop_reason}).",
            )

        try:
            briefing = TrendBriefingContent.model_validate(json.loads(result.raw_text))
        except (json.JSONDecodeError, ValidationError) as exc:
            self.ai_repo.finalize_ledger_call(
                ledger.id,
                status="failed",
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                actual_usd=actual_usd,
                actual_krw=actual_krw,
                error_code="invalid_json_schema",
            )
            raise AiServiceError(
                422,
                "invalid_json_schema",
                "모델 응답이 지정된 JSON 스키마와 일치하지 않습니다.",
            ) from exc

        try:
            verify_trend_briefing(snapshot, briefing)
        except TrendVerificationError as exc:
            self.ai_repo.finalize_ledger_call(
                ledger.id,
                status="citation_failed",
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                actual_usd=actual_usd,
                actual_krw=actual_krw,
                error_code="citation_verification_failed",
            )
            raise AiServiceError(
                422,
                "citation_verification_failed",
                f"지표 인용·수치 검증에 실패해 요약을 표시하지 않습니다: {exc}",
            ) from exc

        rendered_briefing = render_trend_briefing_placeholders(snapshot, briefing)

        saved = self.ai_repo.complete_feature_call(
            ledger=ledger,
            content_json=rendered_briefing.model_dump_json(),
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            actual_usd=actual_usd,
            actual_krw=actual_krw,
        )
        return self._to_response(snapshot, saved, reused=False)
