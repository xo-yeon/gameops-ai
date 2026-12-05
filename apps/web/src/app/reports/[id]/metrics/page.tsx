"use client";

import { useParams } from "next/navigation";
import { DailyMetricsCharts } from "@/components/DailyMetricsCharts";
import { DailyMetricsTable } from "@/components/DailyMetricsTable";
import { ReportDetailChrome } from "@/components/ReportDetailChrome";
import { useReportDetail } from "@/hooks/useReportDetail";

export default function ReportMetricsPage() {
  const params = useParams<{ id: string }>();
  const reportId = decodeURIComponent(params.id || "");
  const { report, loading, notFound, error } = useReportDetail(reportId);

  return (
    <ReportDetailChrome
      reportId={reportId}
      report={report}
      loading={loading}
      notFound={notFound}
      error={error}
    >
      {report && (
        <>
          <DailyMetricsCharts
            dailyMetrics={report.daily_metrics}
            anomalyCandidates={report.anomaly_candidates}
            reportId={report.report_id}
          />
          <DailyMetricsTable
            dailyMetrics={report.daily_metrics}
            metricDefinitions={report.metric_definitions}
          />
        </>
      )}
    </ReportDetailChrome>
  );
}
