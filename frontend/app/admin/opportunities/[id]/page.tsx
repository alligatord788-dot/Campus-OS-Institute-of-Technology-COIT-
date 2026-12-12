"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { patch, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { ApplicantsTable } from "@/components/applicants";
import { ErrorState, Loading, Notice, PageHead } from "@/components/ui";

export default function CorpApplicants() {
  const { id } = useParams<{ id: string }>();
  const { data, error, reload } = useApi<Json>(`/api/admin/opportunities/${id}/applicants`);
  const { busy, run } = useAsync();
  if (error) return <ErrorState error={error} notFound="Listing not found" />;
  if (!data) return <Loading />;
  const o = data.opportunity;
  const set = async (appId: number, status: string) => { if (await run(() => patch(`/api/admin/applications/${appId}`, { status }), `Moved to ${status}`)) reload(); };
  return (
    <>
      <PageHead title={o.title} sub={`${o.organisation} · ${data.applicants.length} applicants`} actions={<Link className="btn ghost" href="/admin/opportunities">All drives</Link>} />
      {!data.manageable ? <Notice>This is a campus posting by {o.posted_by}. Only that professor can change applicant status; you can view it for placement analytics.</Notice> : null}
      <ApplicantsTable opp={o} applicants={data.applicants} canManage={data.manageable} busy={busy} onStatus={set} />
    </>
  );
}
