"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { patch, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { ApplicantsTable } from "@/components/applicants";
import { ErrorState, Loading, PageHead } from "@/components/ui";

export default function PostingApplicants() {
  const { id } = useParams<{ id: string }>();
  const { data, error, reload } = useApi<Json>(`/api/faculty/postings/${id}/applicants`);
  const { busy, run } = useAsync();
  if (error) return <ErrorState error={error} notFound="This isn't one of your postings" />;
  if (!data) return <Loading />;
  const o = data.opportunity;
  const set = async (appId: number, status: string) => { if (await run(() => patch(`/api/faculty/applications/${appId}`, { status }), `Moved to ${status}`)) reload(); };
  return (
    <>
      <PageHead title={o.title} sub={`${data.applicants.length} applicants · ranked by match · closes ${new Date(o.deadline).toLocaleDateString("en-IN")}`}
        actions={<Link className="btn ghost" href="/faculty/research">All openings</Link>} />
      <ApplicantsTable opp={o} applicants={data.applicants} canManage busy={busy} onStatus={set} />
    </>
  );
}
