"use client";

import { useParams } from "next/navigation";
import { useState } from "react";
import { AiBriefingPanel } from "@/components/AiBriefingPanel";
import { EvidenceInspector } from "@/components/EvidenceInspector";
import { ReportDetailChrome } from "@/components/ReportDetailChrome";
import { useReportDetail } from "@/hooks/useReportDetail";

export default function ReportBriefingPage() {
  const params = useParams<{ id: string }>();
  const reportId = decodeURIComponent(params.id || "");
  const { report, evidenceEvents, loading, notFound, error } =
    useReportDetail(reportId);

  const [selectedEventIds, setSelectedEventIds] = useState<string[]>([]);
  const [activeCandidateId, setActiveCandidateId] = useState<string | null>(null);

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
          <AiBriefingPanel
            reportId={report.report_id}
            inputSource={report.input_source}
            selectedEventIds={selectedEventIds}
            onSelectEvidence={handleSelectEvidence}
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
