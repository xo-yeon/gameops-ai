from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db.models import AiBriefingRow, AiCallLedgerRow, AiFeatureCacheRow


class BudgetExceededError(RuntimeError):
    """Raised when reserving a call would exceed the UTC monthly KRW cap."""


class BriefingInProgressError(RuntimeError):
    """A reservation for the same briefing has not been finalized."""


def current_utc_month() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


def current_utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class AiRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_cached_briefing(
        self, *, report_id: str, model: str, prompt_version: str
    ) -> AiBriefingRow | None:
        stmt = select(AiBriefingRow).where(
            AiBriefingRow.report_id == report_id,
            AiBriefingRow.model == model,
            AiBriefingRow.prompt_version == prompt_version,
        )
        return self.db.scalars(stmt).first()

    def get_month_spent_krw(self, utc_month: str | None = None) -> float:
        month = utc_month or current_utc_month()
        effective_krw = func.coalesce(
            AiCallLedgerRow.actual_krw, AiCallLedgerRow.reserved_krw
        )
        stmt = select(func.coalesce(func.sum(effective_krw), 0.0)).where(
            AiCallLedgerRow.utc_month == month
        )
        total = self.db.execute(stmt).scalar_one()
        return round(float(total), 2)

    def list_ledger_calls(
        self, *, utc_month: str | None = None, limit: int = 100
    ) -> list[AiCallLedgerRow]:
        stmt = select(AiCallLedgerRow)
        if utc_month:
            stmt = stmt.where(AiCallLedgerRow.utc_month == utc_month)
        stmt = stmt.order_by(AiCallLedgerRow.id.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())

    def reserve_budget_call(
        self,
        *,
        report_id: str,
        provider: str,
        model: str,
        prompt_version: str,
        reserved_usd: float,
        reserved_krw: float,
        usd_krw_rate: float,
        monthly_cap_krw: float,
        utc_month: str | None = None,
    ) -> AiCallLedgerRow | AiBriefingRow:
        # End the read transaction from the initial cache lookup. The lock
        # must precede the final cache, in-flight and monthly budget checks.
        self.db.rollback()
        with self.db.begin():
            connection = self.db.connection()
            if connection.dialect.name == "sqlite":
                connection.exec_driver_sql("BEGIN IMMEDIATE")
            elif connection.dialect.name == "postgresql":
                # All GameOps budget reservations in this database share this lock.
                self.db.execute(text("SELECT pg_advisory_xact_lock(1042138, 1)"))
            else:
                raise RuntimeError("Unsupported database for AI budget reservation")

            pending = select(AiCallLedgerRow.id).where(
                AiCallLedgerRow.report_id == report_id,
                AiCallLedgerRow.model == model,
                AiCallLedgerRow.prompt_version == prompt_version,
                AiCallLedgerRow.status == "reserved",
            )
            if self.db.scalars(pending.limit(1)).first() is not None:
                raise BriefingInProgressError()

            cached = self.get_cached_briefing(
                report_id=report_id, model=model, prompt_version=prompt_version
            )
            if cached is not None:
                return cached

            called_at = datetime.now(timezone.utc)
            month = utc_month or called_at.strftime("%Y-%m")
            current_spent = self.get_month_spent_krw(month)
            if round(current_spent + reserved_krw, 2) > monthly_cap_krw:
                raise BudgetExceededError(
                    f"이번 달(UTC {month}) 예상 누적액({current_spent + reserved_krw:.2f}원)이 "
                    f"월 한도({monthly_cap_krw:.0f}원)를 초과하여 호출을 차단했습니다."
                )

            row = AiCallLedgerRow(
                called_at_utc=called_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
                utc_month=month,
                feature_type="report_briefing",
                target_id=report_id,
                report_id=report_id,
                provider=provider,
                model=model,
                prompt_version=prompt_version,
                input_tokens=None,
                output_tokens=None,
                reserved_usd=reserved_usd,
                reserved_krw=reserved_krw,
                actual_usd=None,
                actual_krw=None,
                usd_krw_rate=usd_krw_rate,
                status="reserved",
                error_code=None,
            )
            self.db.add(row)
            return row

    def finalize_ledger_call(
        self,
        ledger_id: int,
        *,
        status: str,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
        actual_usd: float | None = None,
        actual_krw: float | None = None,
        error_code: str | None = None,
    ) -> AiCallLedgerRow:
        row = self.db.get(AiCallLedgerRow, ledger_id)
        if row is None:
            raise RuntimeError(f"Ledger row {ledger_id} missing")
        row.status = status
        row.error_code = error_code
        row.input_tokens = input_tokens
        row.output_tokens = output_tokens
        # Unknown usage leaves the reservation counted.
        row.actual_usd = actual_usd
        row.actual_krw = actual_krw
        self.db.commit()
        return row

    def complete_briefing_call(
        self,
        *,
        ledger: AiCallLedgerRow,
        briefing_json: str,
        input_tokens: int | None,
        output_tokens: int | None,
        actual_usd: float | None,
        actual_krw: float | None,
    ) -> AiBriefingRow:
        ledger.status = "succeeded"
        ledger.input_tokens = input_tokens
        ledger.output_tokens = output_tokens
        ledger.actual_usd = actual_usd
        ledger.actual_krw = actual_krw
        row = AiBriefingRow(
            report_id=ledger.report_id,
            provider=ledger.provider,
            model=ledger.model,
            prompt_version=ledger.prompt_version,
            briefing_json=briefing_json,
            input_tokens=input_tokens or 0,
            output_tokens=output_tokens or 0,
            estimated_usd=actual_usd if actual_usd is not None else ledger.reserved_usd,
            estimated_krw=actual_krw if actual_krw is not None else ledger.reserved_krw,
            usd_krw_rate=ledger.usd_krw_rate,
            created_at_utc=current_utc_iso(),
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def get_feature_cache(
        self,
        *,
        feature_type: str,
        target_id: str,
        model: str,
        prompt_version: str,
    ) -> AiFeatureCacheRow | None:
        stmt = select(AiFeatureCacheRow).where(
            AiFeatureCacheRow.feature_type == feature_type,
            AiFeatureCacheRow.target_id == target_id,
            AiFeatureCacheRow.model == model,
            AiFeatureCacheRow.prompt_version == prompt_version,
        )
        return self.db.scalars(stmt).first()

    def reserve_feature_call(
        self,
        *,
        feature_type: str,
        target_id: str,
        provider: str,
        model: str,
        prompt_version: str,
        reserved_usd: float,
        reserved_krw: float,
        usd_krw_rate: float,
        monthly_cap_krw: float,
        utc_month: str | None = None,
    ) -> AiCallLedgerRow | AiFeatureCacheRow:
        self.db.rollback()
        with self.db.begin():
            connection = self.db.connection()
            if connection.dialect.name == "sqlite":
                connection.exec_driver_sql("BEGIN IMMEDIATE")
            elif connection.dialect.name == "postgresql":
                self.db.execute(text("SELECT pg_advisory_xact_lock(1042138, 1)"))
            else:
                raise RuntimeError("Unsupported database for AI budget reservation")

            pending = select(AiCallLedgerRow.id).where(
                AiCallLedgerRow.feature_type == feature_type,
                AiCallLedgerRow.target_id == target_id,
                AiCallLedgerRow.model == model,
                AiCallLedgerRow.prompt_version == prompt_version,
                AiCallLedgerRow.status == "reserved",
            )
            if self.db.scalars(pending.limit(1)).first() is not None:
                raise BriefingInProgressError()

            cached = self.get_feature_cache(
                feature_type=feature_type,
                target_id=target_id,
                model=model,
                prompt_version=prompt_version,
            )
            if cached is not None:
                return cached

            called_at = datetime.now(timezone.utc)
            month = utc_month or called_at.strftime("%Y-%m")
            current_spent = self.get_month_spent_krw(month)
            if round(current_spent + reserved_krw, 2) > monthly_cap_krw:
                raise BudgetExceededError(
                    f"이번 달(UTC {month}) 예상 누적액({current_spent + reserved_krw:.2f}원)이 "
                    f"월 한도({monthly_cap_krw:.0f}원)를 초과하여 호출을 차단했습니다."
                )

            row = AiCallLedgerRow(
                called_at_utc=called_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
                utc_month=month,
                feature_type=feature_type,
                target_id=target_id,
                report_id=None,
                provider=provider,
                model=model,
                prompt_version=prompt_version,
                input_tokens=None,
                output_tokens=None,
                reserved_usd=reserved_usd,
                reserved_krw=reserved_krw,
                actual_usd=None,
                actual_krw=None,
                usd_krw_rate=usd_krw_rate,
                status="reserved",
                error_code=None,
            )
            self.db.add(row)
            return row

    def complete_feature_call(
        self,
        *,
        ledger: AiCallLedgerRow,
        content_json: str,
        input_tokens: int | None,
        output_tokens: int | None,
        actual_usd: float | None,
        actual_krw: float | None,
    ) -> AiFeatureCacheRow:
        ledger.status = "succeeded"
        ledger.input_tokens = input_tokens
        ledger.output_tokens = output_tokens
        ledger.actual_usd = actual_usd
        ledger.actual_krw = actual_krw
        row = AiFeatureCacheRow(
            feature_type=ledger.feature_type,
            target_id=ledger.target_id or "",
            provider=ledger.provider,
            model=ledger.model,
            prompt_version=ledger.prompt_version,
            content_json=content_json,
            input_tokens=input_tokens or 0,
            output_tokens=output_tokens or 0,
            estimated_usd=actual_usd if actual_usd is not None else ledger.reserved_usd,
            estimated_krw=actual_krw if actual_krw is not None else ledger.reserved_krw,
            usd_krw_rate=ledger.usd_krw_rate,
            created_at_utc=current_utc_iso(),
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row
