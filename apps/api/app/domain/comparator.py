from __future__ import annotations

from app.schemas.report import (
    AnomalyDiffItem,
    DailyMetricDiffRow,
    ReportComparisonResponse,
    ReviewReport,
)


def compare_reports(
    report_a: ReviewReport, report_b: ReviewReport
) -> ReportComparisonResponse:
    warnings: list[str] = []
    if report_a.input_sha256 != report_b.input_sha256:
        warnings.append(
            f"두 리포트의 입력 해시(input_sha256)가 다릅니다 "
            f"(A: {report_a.input_sha256[:12]}… / B: {report_b.input_sha256[:12]}…). "
            "서로 다른 관측 데이터셋 간의 비교이며, 차이의 원인은 추정하지 않습니다."
        )
    if report_a.engine_version != report_b.engine_version:
        warnings.append(
            f"분석 엔진 버전이 다릅니다 "
            f"(A: {report_a.engine_version} / B: {report_b.engine_version}). "
            "판정 규칙 변경이 결과에 영향을 주었을 수 있습니다."
        )
    if (
        report_a.observation_window.completed_utc_days
        != report_b.observation_window.completed_utc_days
        or report_a.observation_window.has_partial_day
        != report_b.observation_window.has_partial_day
    ):
        warnings.append(
            f"관측 기간이 다릅니다 "
            f"(A: 완료 {report_a.observation_window.completed_utc_days}일"
            f"{' + 부분일자' if report_a.observation_window.has_partial_day else ''}, "
            f"B: 완료 {report_b.observation_window.completed_utc_days}일"
            f"{' + 부분일자' if report_b.observation_window.has_partial_day else ''})."
        )
    if report_a.epoch_start_utc != report_b.epoch_start_utc:
        warnings.append(
            f"UTC 기준 시작 시각이 다릅니다 "
            f"(A: {report_a.epoch_start_utc or '미지정'} / B: {report_b.epoch_start_utc or '미지정'})."
        )

    # Side-by-side daily metrics aligned by day_index
    a_by_day = {m.day_index: m for m in report_a.daily_metrics}
    b_by_day = {m.day_index: m for m in report_b.daily_metrics}
    all_days = sorted(set(a_by_day.keys()) | set(b_by_day.keys()))

    daily_diffs: list[DailyMetricDiffRow] = []
    for d in all_days:
        ma = a_by_day.get(d)
        mb = b_by_day.get(d)
        dau_a = ma.dau if ma else None
        dau_b = mb.dau if mb else None
        sup_a = ma.currency_supply if ma else None
        sup_b = mb.currency_supply if mb else None
        snk_a = ma.currency_sink if ma else None
        snk_b = mb.currency_sink if mb else None
        top1_a = ma.top1_user_supply_share if ma else None
        top1_b = mb.top1_user_supply_share if mb else None

        daily_diffs.append(
            DailyMetricDiffRow(
                day_index=d,
                utc_date_a=ma.utc_date if ma else None,
                utc_date_b=mb.utc_date if mb else None,
                is_partial_a=ma.is_partial if ma else False,
                is_partial_b=mb.is_partial if mb else False,
                dau_a=dau_a,
                dau_b=dau_b,
                dau_delta=(dau_b - dau_a) if (dau_a is not None and dau_b is not None) else None,
                supply_a=sup_a,
                supply_b=sup_b,
                supply_delta=round(sup_b - sup_a, 4)
                if (sup_a is not None and sup_b is not None)
                else None,
                sink_a=snk_a,
                sink_b=snk_b,
                sink_delta=round(snk_b - snk_a, 4)
                if (snk_a is not None and snk_b is not None)
                else None,
                top1_share_a=top1_a,
                top1_share_b=top1_b,
            )
        )

    # Anomaly candidate diff matched by category
    a_by_cat = {c.category: c for c in report_a.anomaly_candidates}
    b_by_cat = {c.category: c for c in report_b.anomaly_candidates}
    all_cats = sorted(set(a_by_cat.keys()) | set(b_by_cat.keys()))

    anomaly_diffs: list[AnomalyDiffItem] = []
    for cat in all_cats:
        ca = a_by_cat.get(cat)
        cb = b_by_cat.get(cat)
        if ca is None and cb is not None:
            anomaly_diffs.append(
                AnomalyDiffItem(
                    change="added",
                    category=cat,
                    candidate_a=None,
                    candidate_b=cb,
                )
            )
        elif ca is not None and cb is None:
            anomaly_diffs.append(
                AnomalyDiffItem(
                    change="removed",
                    category=cat,
                    candidate_a=ca,
                    candidate_b=None,
                )
            )
        elif ca is not None and cb is not None:
            anomaly_diffs.append(
                AnomalyDiffItem(
                    change="persisted",
                    category=cat,
                    candidate_a=ca,
                    candidate_b=cb,
                )
            )

    return ReportComparisonResponse(
        report_a=report_a,
        report_b=report_b,
        warnings=warnings,
        daily_metric_diffs=daily_diffs,
        anomaly_diffs=anomaly_diffs,
        limitations=[
            "리포트 비교는 두 관측 결과의 수치·이상 후보 차이를 사실대로 나열할 뿐 차이의 인과관계를 추정하지 않습니다.",
        ],
    )
