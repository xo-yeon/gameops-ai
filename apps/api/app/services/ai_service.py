from __future__ import annotations

import json
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import Settings, settings as default_settings
from app.db.models import AiBriefingRow
from app.domain.briefing import (
    BRIEFING_JSON_SCHEMA,
    SYSTEM_PROMPT,
    CitationVerificationError,
    build_user_prompt,
    calculate_cost_usd_krw,
    estimate_max_reservation_usd_krw,
    verify_briefing_citations,
)
from app.repositories.ai_repository import (
    AiRepository,
    BriefingInProgressError,
    BudgetExceededError,
    current_utc_month,
)
from app.repositories.report_repository import ReportRepository
from app.schemas.ai import (
    AiBudgetSummary,
    AiCallLedgerItem,
    AiStatusResponse,
    AiUsageResponse,
    BriefingContent,
    BriefingMetadata,
    BriefingResponse,
)
from app.schemas.report import ReviewReport
from app.services.ai_provider import (
    AnthropicBriefingProvider,
    BriefingProvider,
    ProviderCallError,
    ProviderTimeoutError,
)


class AiServiceError(Exception):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


class AiBriefingService:
    def __init__(
        self,
        db: Session,
        *,
        cfg: Settings | None = None,
        provider: BriefingProvider | None = None,
    ) -> None:
        self.db = db
        self.cfg = cfg or default_settings
        self.report_repo = ReportRepository(db)
        self.ai_repo = AiRepository(db)
        self._provider = provider

    def _has_api_key(self) -> bool:
        if self._provider is not None:
            return True
        if self.cfg.anthropic_api_key is None:
            return False
        return bool(self.cfg.anthropic_api_key.get_secret_value().strip())

    def get_budget_summary(self) -> AiBudgetSummary:
        month = current_utc_month()
        spent = self.ai_repo.get_month_spent_krw(month)
        remaining = round(max(0.0, self.cfg.ai_monthly_cap_krw - spent), 2)
        return AiBudgetSummary(
            utc_month=month,
            monthly_cap_krw=self.cfg.ai_monthly_cap_krw,
            month_spent_krw=spent,
            month_remaining_krw=remaining,
            usd_krw_rate=self.cfg.usd_krw_rate,
            is_estimate=True,
        )

    def get_status(self) -> AiStatusResponse:
        key_ok = self._has_api_key()
        budget = self.get_budget_summary()
        configured_enabled = bool(self.cfg.ai_enabled)
        budget_exhausted = budget.month_remaining_krw <= 0.0
        enabled = configured_enabled and not budget_exhausted
        ready = enabled and key_ok
        reason: str | None = None
        if not configured_enabled:
            reason = "GAMEOPS_AI_ENABLED=false로 설정되어 AI 호출이 비활성화되어 있습니다."
        elif budget_exhausted:
            reason = (
                f"이번 달 AI 사용액({budget.month_spent_krw:,.2f}원)이 월 한도({budget.monthly_cap_krw:,.0f}원)에 도달해 "
                "AI 호출이 자동으로 비활성화(enabled=false)되었습니다."
            )
        elif not key_ok:
            reason = "ANTHROPIC_API_KEY가 설정되어 있지 않아 AI 호출을 생성할 수 없습니다."

        return AiStatusResponse(
            enabled=enabled,
            key_configured=key_ok,
            ready=ready,
            provider=self.cfg.ai_provider,
            model=self.cfg.ai_model,
            prompt_version=self.cfg.ai_prompt_version,
            budget=budget,
            reason=reason,
        )

    def get_usage(self, *, utc_month: str | None = None, limit: int = 100) -> AiUsageResponse:
        status = self.get_status()
        target_month = utc_month or status.budget.utc_month
        rows = self.ai_repo.list_ledger_calls(utc_month=utc_month, limit=limit)
        month_rows = self.ai_repo.list_ledger_calls(utc_month=target_month, limit=1000)
        succeeded = sum(1 for r in month_rows if r.status == "succeeded")
        items = [
            AiCallLedgerItem(
                id=r.id,
                called_at_utc=r.called_at_utc,
                utc_month=r.utc_month,
                report_id=r.report_id or r.target_id or "-",
                provider=r.provider,
                model=r.model,
                prompt_version=r.prompt_version,
                input_tokens=r.input_tokens,
                output_tokens=r.output_tokens,
                reserved_usd=r.reserved_usd,
                reserved_krw=r.reserved_krw,
                actual_usd=r.actual_usd,
                actual_krw=r.actual_krw,
                effective_krw=round(
                    r.actual_krw if r.actual_krw is not None else r.reserved_krw, 2
                ),
                usd_krw_rate=r.usd_krw_rate,
                status=r.status,
                error_code=r.error_code,
            )
            for r in rows
        ]
        return AiUsageResponse(
            ai_status=status,
            total_calls_in_month=len(month_rows),
            succeeded_calls_in_month=succeeded,
            ledger=items,
        )

    def get_briefing(self, report_id: str) -> BriefingResponse:
        row = self.report_repo.get_report(report_id)
        if row is None:
            raise AiServiceError(404, "report_not_found", f"Report '{report_id}' not found")

        cached = self.ai_repo.get_cached_briefing(
            report_id=report_id,
            model=self.cfg.ai_model,
            prompt_version=self.cfg.ai_prompt_version,
        )
        if cached is None:
            return BriefingResponse(briefing=None, metadata=None, ai_status=self.get_status())

        return self._briefing_response(cached, reused=True)

    def _briefing_response(
        self, row: AiBriefingRow, *, reused: bool
    ) -> BriefingResponse:
        return BriefingResponse(
            briefing=BriefingContent.model_validate_json(row.briefing_json),
            metadata=BriefingMetadata(
                report_id=row.report_id,
                provider=row.provider,
                model=row.model,
                prompt_version=row.prompt_version,
                input_tokens=row.input_tokens,
                output_tokens=row.output_tokens,
                estimated_usd=row.estimated_usd,
                estimated_krw=row.estimated_krw,
                usd_krw_rate=row.usd_krw_rate,
                cached=reused,
                created_at_utc=row.created_at_utc,
                is_estimate=True,
            ),
            ai_status=self.get_status(),
        )

    def _resolve_provider(self) -> BriefingProvider:
        if self._provider is not None:
            return self._provider
        if self.cfg.anthropic_api_key is None or not self.cfg.anthropic_api_key.get_secret_value().strip():
            raise AiServiceError(
                503,
                "ai_disabled",
                "ANTHROPIC_API_KEY가 설정되어 있지 않습니다.",
            )
        return AnthropicBriefingProvider(
            api_key=self.cfg.anthropic_api_key.get_secret_value().strip(),
            timeout_seconds=self.cfg.ai_timeout_seconds,
        )

    def generate_briefing(self, report_id: str) -> BriefingResponse:
        row = self.report_repo.get_report(report_id)
        if row is None:
            raise AiServiceError(404, "report_not_found", f"Report '{report_id}' not found")

        report = ReviewReport.model_validate_json(row.report_json)

        # 1. Cache check first (no new API call or budget charge on cache hit)
        cached = self.ai_repo.get_cached_briefing(
            report_id=report_id,
            model=self.cfg.ai_model,
            prompt_version=self.cfg.ai_prompt_version,
        )
        if cached is not None:
            return self._briefing_response(cached, reused=True)

        # 2. Enforce enabled + API key + synthetic-only policy
        if not self.cfg.ai_enabled:
            raise AiServiceError(
                503,
                "ai_disabled",
                "AI 브리핑이 비활성화되어 있습니다(GAMEOPS_AI_ENABLED=false).",
            )
        if not self._has_api_key():
            raise AiServiceError(
                503,
                "ai_key_missing",
                "ANTHROPIC_API_KEY가 설정되어 있지 않습니다.",
            )
        if report.input_source != "synthetic":
            raise AiServiceError(
                400,
                "non_synthetic_forbidden",
                "현재 정책상 input_source='synthetic'인 리포트만 AI 브리핑을 생성할 수 있습니다.",
            )

        provider = self._resolve_provider()
        user_prompt = build_user_prompt(report)
        reserved_usd, reserved_krw = estimate_max_reservation_usd_krw(
            SYSTEM_PROMPT,
            user_prompt,
            max_tokens=self.cfg.ai_max_tokens,
            input_usd_per_mtok=self.cfg.ai_input_usd_per_mtok,
            output_usd_per_mtok=self.cfg.ai_output_usd_per_mtok,
            usd_krw_rate=self.cfg.usd_krw_rate,
        )

        # 3. Atomic pre-call budget reservation
        try:
            ledger = self.ai_repo.reserve_budget_call(
                report_id=report_id,
                provider=provider.provider_name,
                model=self.cfg.ai_model,
                prompt_version=self.cfg.ai_prompt_version,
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
                "같은 브리핑 생성 요청이 진행 중입니다. 잠시 후 다시 조회하세요.",
            ) from exc
        if isinstance(ledger, AiBriefingRow):
            return self._briefing_response(ledger, reused=True)

        # 4. Call provider (single model, no fallback)
        try:
            result = provider.generate_briefing(
                model=self.cfg.ai_model,
                system_prompt=SYSTEM_PROMPT,
                user_prompt=user_prompt,
                json_schema=BRIEFING_JSON_SCHEMA,
                max_tokens=self.cfg.ai_max_tokens,
                effort="low",
            )
        except ProviderTimeoutError as exc:
            # Usage unknown -> keep reserved_krw in ledger
            self.ai_repo.finalize_ledger_call(
                ledger.id, status="timeout", error_code="provider_timeout"
            )
            raise AiServiceError(
                504,
                "provider_timeout",
                "AI 브리핑 생성 요청이 시간 초과되었습니다(안전상 예약액 유지).",
            ) from exc
        except ProviderCallError as exc:
            self.ai_repo.finalize_ledger_call(
                ledger.id, status="failed", error_code="provider_error"
            )
            raise AiServiceError(
                502,
                "provider_error",
                "AI 모델 호출 중 오류가 발생했습니다.",
            ) from exc
        except Exception as exc:
            self.ai_repo.finalize_ledger_call(
                ledger.id, status="failed", error_code="unexpected_error"
            )
            raise AiServiceError(
                502,
                "unexpected_error",
                "AI 브리핑 처리 중 예기치 않은 오류가 발생했습니다.",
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

        # 5. Reject refusal / max_tokens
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
                f"모델 응답이 중단되었습니다(stop_reason={result.stop_reason}). 브리핑을 표시하지 않습니다.",
            )

        # 6. Validate structured JSON + strict citation check
        try:
            parsed_raw = json.loads(result.raw_text)
            briefing = BriefingContent.model_validate(parsed_raw)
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
                "모델 응답이 지정된 JSON 스키마와 일치하지 않아 브리핑을 표시하지 않습니다.",
            ) from exc

        try:
            verify_briefing_citations(report, briefing)
        except CitationVerificationError as exc:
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
                f"인용 검증에 실패하여 브리핑 전체를 표시하지 않습니다: {exc}",
            ) from exc

        # Publish the validated briefing and settle the reservation together.
        saved = self.ai_repo.complete_briefing_call(
            ledger=ledger,
            briefing_json=briefing.model_dump_json(),
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            actual_usd=actual_usd,
            actual_krw=actual_krw,
        )
        return self._briefing_response(saved, reused=False)
