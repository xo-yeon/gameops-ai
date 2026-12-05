"use client";

import { useParams, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { AnomalyCandidatesPanel } from "@/components/AnomalyCandidatesPanel";
import { EvidenceInspector } from "@/components/EvidenceInspector";
import { ReportDetailChrome } from "@/components/ReportDetailChrome";
import { useReportDetail } from "@/hooks/useReportDetail";

function ReportAnomaliesInner() {
  const params = useParams<{ id: string }>();
  const searchParams = useSearchParams();
  const reportId = decodeURIComponent(params.id || "");
  const initialCandidate = searchParams.get("candidate");

  const {
    report,
    triageRecords,
    evidenceEvents,
    loading,
    notFound,
    error,
    addTriage,
  } = useReportDetail(reportId);

  const [selectedEventIds, setSelectedEventIds] = useState<string[]>([]);
  const [activeCandidateId, setActiveCandidateId] = useState<string | null>(null);

  useEffect(() => {
    if (!report || !initialCandidate) return;
    const found = report.anomaly_candidates.find(
      (c) => c.candidate_id === initialCandidate
    );
    if (found) {
      setActiveCandidateId(found.candidate_id);
      setSelectedEventIds(found.evidence_event_ids);
    }
  }, [report, initialCandidate]);

  const handleSelectEvidence = (candidateId: string, eventIds: string[]) => {
    setActiveCandidateId(candidateId);
    setSelectedEventIds(eventIds);
    document
      .getElementById("evidence-inspector")
      ?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  };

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
          <AnomalyCandidatesPanel
            candidates={report.anomaly_candidates}
            triageRecords={triageRecords}
            selectedEventIds={selectedEventIds}
            onSelectEvidence={handleSelectEvidence}
            onSubmitTriage={addTriage}
          />
          <EvidenceInspector
            events={evidenceEvents}
            selectedEventIds={selectedEventIds}
            activeCandidateId={activeCandidateId}
            onClearFilter={() => {
              setSelectedEventIds([]);
              setActiveCandidateId(null);
            }}
          />
        </>
      )}
    </ReportDetailChrome>
  );
}

export default function ReportAnomaliesPage() {
  return (
    <Suspense
      fallback={
        <main className="mx-auto max-w-6xl px-4 py-12 text-center text-xs text-slate-500">
          이상 후보와 근거 화면을 불러오는 중입니다...
        </main>
      }
    >
      <ReportAnomaliesInner />
    </Suspense>
  );
}
