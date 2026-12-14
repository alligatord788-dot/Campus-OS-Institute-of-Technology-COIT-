"use client";
import { useState } from "react";
import { Download } from "lucide-react";
import { fmt, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { Card, Empty, Field, Loading, Modal, Notice, PageHead, StatusChip, Tabs } from "@/components/ui";

function Invoices() {
  const [status, setStatus] = useState("overdue");
  const { data, reload } = useApi<Json>(`/api/admin/fees/invoices?status=${status}`, [status]);
  const { busy, run } = useAsync();
  const [rec, setRec] = useState<Json>(null);
  const [paymentForm, setPaymentForm] = useState({ amount: "", channel: "offline_dd", reference: "" });
  const save = async () => {
    const r = await run(() => post("/api/admin/fees/payments", { invoice_id: rec.invoice_id, amount: Number(paymentForm.amount), channel: paymentForm.channel, reference: paymentForm.reference || null }),
      "Payment recorded — verify it under Payments");
    if (r) { setRec(null); reload(); }
  };
  return (
    <>
      <div className="row">
        <Tabs value={status} onChange={setStatus} items={["overdue", "pending", "partially_waived", "paid", "waived"].map((s) => ({ value: s, label: fmt.title(s) }))} />
        <span className="spacer" /><a className="btn sm" href="/api/admin/fees/export.csv"><Download size={14} />Export CSV</a>
      </div>
      {!data ? <Loading /> : data.invoices.length === 0 ? <Card><Empty title={`No ${fmt.title(status).toLowerCase()} invoices`} /></Card> : (
        <Card className="flush">
          <div className="table-wrap" style={{ maxHeight: 560 }}>
            <table className="t compact">
              <thead><tr><th>Student</th><th>Dept</th><th className="num">Due</th><th className="num">Paid</th><th className="num">Waived</th><th className="num">Balance</th><th>Due date</th><th>Status</th><th /></tr></thead>
              <tbody>{data.invoices.map((i: Json) => (
                <tr key={i.invoice_id}><td><strong>{i.student.name}</strong> <span className="mono small muted">{i.student.roll_no}</span></td><td>{i.student.department}</td>
                  <td className="num">{fmt.inr(i.amount_due)}</td><td className="num">{fmt.inr(i.amount_paid)}</td><td className="num">{fmt.inr(i.amount_waived)}</td>
                  <td className="num"><strong>{fmt.inr(i.balance)}</strong></td><td className="small">{fmt.date(i.due_date)}</td><td><StatusChip status={i.status} /></td>
                  <td>{i.balance > 0 ? <button className="btn sm" onClick={() => { setRec(i); setPaymentForm({ amount: String(i.balance), channel: "offline_dd", reference: "" }); }} type="button">Record payment</button> : null}</td></tr>))}</tbody>
            </table>
          </div>
        </Card>
      )}
      {rec ? (
        <Modal title={`Record offline payment · ${rec.student.name}`} onClose={() => setRec(null)}>
          <p className="small muted">The payment is saved as pending verification and only reduces the balance once verified (four-eyes check).</p>
          <div className="grid g2">
            <Field label="Amount (₹)"><input className="input mono" value={paymentForm.amount} onChange={(e) => setPaymentForm({ ...paymentForm, amount: e.target.value.replace(/[^\d.]/g, "") })} /></Field>
            <Field label="Channel"><select className="input" value={paymentForm.channel} onChange={(e) => setPaymentForm({ ...paymentForm, channel: e.target.value })}>
              <option value="offline_dd">Demand draft</option><option value="offline_neft">NEFT</option><option value="offline_cash">Cash</option></select></Field>
          </div>
          <Field label="Reference (DD / UTR number)" hint="Leave blank to generate one. Never enter account numbers."><input className="input mono" maxLength={30} value={paymentForm.reference} onChange={(e) => setPaymentForm({ ...paymentForm, reference: e.target.value })} /></Field>
          <div className="row"><button className="btn primary" disabled={busy || !Number(paymentForm.amount)} onClick={save} type="button">Save as pending verification</button></div>
        </Modal>
      ) : null}
    </>
  );
}

function Payments() {
  const [status, setStatus] = useState("pending_verification");
  const { data, reload } = useApi<Json>(`/api/admin/fees/payments?status=${status}`, [status]);
  const { busy, run } = useAsync();
  const verify = async (id: number) => { if (await run(() => post(`/api/admin/fees/payments/${id}/verify`), "Payment verified")) reload(); };
  return (
    <>
      <Tabs value={status} onChange={setStatus} items={[{ value: "pending_verification", label: "To verify" }, { value: "success", label: "Simulated (student)" }, { value: "verified", label: "Verified" }, { value: "failed", label: "Failed" }]} />
      {!data ? <Loading /> : data.payments.length === 0 ? <Card><Empty title="Nothing here" /></Card> : (
        <Card className="flush">
          <div className="table-wrap" style={{ maxHeight: 560 }}>
            <table className="t compact">
              <thead><tr><th>Date</th><th>Student</th><th>Reference</th><th>Channel</th><th className="num">Amount</th><th>Source</th><th>Status</th><th /></tr></thead>
              <tbody>{data.payments.map((p: Json) => (
                <tr key={p.payment_id}><td className="small">{fmt.dt(p.paid_on)}</td><td>{p.student.name} <span className="mono small muted">{p.student.roll_no}</span></td>
                  <td className="mono small">{p.reference}</td><td className="small">{fmt.title(p.channel.replace("sim_", "").replace("offline_", ""))}</td><td className="num">{fmt.inr(p.amount)}</td>
                  <td>{p.simulated ? <span className="chip outline">Simulated</span> : <span className="chip outline">Recorded by admin</span>}</td><td><StatusChip status={p.status} /></td>
                  <td>{p.status === "pending_verification" ? <button className="btn sm primary" disabled={busy} onClick={() => verify(p.payment_id)} type="button">Verify</button> : null}</td></tr>))}</tbody>
            </table>
          </div>
        </Card>
      )}
    </>
  );
}

function Waivers() {
  const [status, setStatus] = useState("submitted");
  const { data, reload } = useApi<Json>(`/api/admin/fees/waivers?status=${status}`, [status]);
  const { busy, run } = useAsync();
  const [dec, setDec] = useState<Json>(null);
  const [remarks, setRemarks] = useState("");
  const [amount, setAmount] = useState("");
  const decide = async (decision: string) => {
    const r = await run(() => post(`/api/admin/fees/waivers/${dec.waiver_id}/decide`, { decision, remarks, amount: amount ? Number(amount) : null }), `Waiver ${decision}`);
    if (r) { setDec(null); setRemarks(""); reload(); }
  };
  return (
    <>
      <Tabs value={status} onChange={setStatus} items={[{ value: "submitted", label: "Queue" }, { value: "approved", label: "Approved" }, { value: "rejected", label: "Rejected" }]} />
      {!data ? <Loading /> : data.waivers.length === 0 ? <Card><Empty title="Queue is empty" /></Card> : (
        <div className="grid g2">{data.waivers.map((w: Json) => (
          <Card key={w.waiver_id} title={<div><h3>{w.student.name}</h3><span className="small muted mono">{w.student.roll_no} · CGPA {w.student.cgpa?.toFixed(2)}</span></div>}
            actions={<StatusChip status={w.status} />}>
            <div className="stack tight">
              <div className="row"><span className="chip outline">{fmt.title(w.type)}</span><span className="mono">{fmt.inr(w.requested_amount)}</span><span className="small muted">{fmt.date(w.created_at)}</span></div>
              <p className="small text-2">{w.reason}</p>
              {w.remarks ? <p className="small">Remarks: <em>{w.remarks}</em></p> : null}
              {w.status === "submitted" ? <div className="row"><button className="btn sm primary" onClick={() => { setDec(w); setAmount(String(w.requested_amount)); }} type="button">Decide</button></div> : null}
            </div>
          </Card>))}</div>
      )}
      {dec ? (
        <Modal title={`Decide waiver · ${dec.student.name}`} onClose={() => setDec(null)}>
          <Field label="Amount to approve (₹)" hint="Capped at the student's outstanding balance."><input className="input mono" value={amount} onChange={(e) => setAmount(e.target.value.replace(/[^\d.]/g, ""))} /></Field>
          <Field label="Remarks (required, shown to the student)"><textarea className="input" value={remarks} onChange={(e) => setRemarks(e.target.value)} /></Field>
          <div className="row"><button className="btn primary" disabled={busy || remarks.trim().length < 5} onClick={() => decide("approved")} type="button">Approve</button>
            <button className="btn danger" disabled={busy || remarks.trim().length < 5} onClick={() => decide("rejected")} type="button">Reject</button></div>
        </Modal>
      ) : null}
    </>
  );
}

export default function Fees() {
  const [tab, setTab] = useState<"invoices" | "payments" | "waivers">("invoices");
  return (
    <>
      <PageHead title="Fees & waivers" sub="Invoices, offline payments with verification, student-side simulated payments and the waiver queue." />
      <Notice tone="warn">No real payment gateway is connected. Student payments are simulated and labelled as such.</Notice>
      <Tabs value={tab} onChange={setTab} items={[{ value: "invoices", label: "Invoices" }, { value: "payments", label: "Payments" }, { value: "waivers", label: "Waivers & scholarships" }]} />
      {tab === "invoices" ? <Invoices /> : tab === "payments" ? <Payments /> : <Waivers />}
    </>
  );
}
