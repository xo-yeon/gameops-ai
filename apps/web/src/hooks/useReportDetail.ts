"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiError, fetchReportById, submitTriage } from "@/lib/api";
import type {
  ObservationEvent,
  ReviewReport,
  TriageRecord,
  TriageVerdict,
} from "@/types/gameops";

export function useReportDetail(reportId: string) {
  const [report, setReport] = useState<ReviewReport | null>(null);
  const [triageRecords, setTriageRecords] = useState<TriageRecord[]>([]);
  const [evidenceEvents, setEvidenceEvents] = useState<ObservationEvent[] | null>(
    null
  );
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!reportId) return;
    let active = true;
    setLoading(true);
    setNotFound(false);
    setError(null);

    fetchReportById(reportId)
      .then((res) => {
        if (!active) return;
        setReport(res.report);
        setTriageRecords(res.triage_records);
        setEvidenceEvents(res.evidence_events);
      })
      .catch((err) => {
        if (!active) return;
        if (err instanceof ApiError && err.status === 404) {
          setNotFound(true);
        } else {
          setError(
            err instanceof Error ? err.message : "리포트를 불러오지 못했습니다."
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [reportId]);

  const addTriage = useCallback(
    async (
      candidateId: string,
      verdict: TriageVerdict,
      reviewer: string,
      note: string
    ) => {
      if (!report) return;
      const created = await submitTriage(report.report_id, {
        candidate_id: candidateId,
        verdict,
        reviewer_label: reviewer,
        note,
      });
      setTriageRecords((prev) => [created, ...prev]);
    },
    [report]
  );

  return {
    report,
    triageRecords,
    evidenceEvents,
    loading,
    notFound,
    error,
    addTriage,
  };
}
