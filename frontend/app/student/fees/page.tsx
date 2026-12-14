"use client";
import { useState } from "react";
import { CreditCard, Download, FileText, Smartphone } from "lucide-react";
import { fmt, post, uid, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { Card, ErrorState, Field, Loading, Modal, Notice, PageHead, Stat, StatusChip } from "@/components/ui";

const CH = [
  { id: "sim_upi", label: "UPI", icon: <Smartphone size={16} /> },
  { id: "sim_card", label: "Card", icon: <CreditCard size={16} /> },
  { id: "sim_challan", label: "Bank challan", icon: <FileText size={16} /> },
];

export default function Fees() {
  const { data, error, reload } = useApi<Json>("/api/student/fees");
  const { busy, run } = useAsync();
  const [pay, setPay] = useState<Json>(null);
  const [channel, setChannel] = useState("sim_upi");
  const [key, setKey] = useState("");
  const [paymentOutcome, setPaymentOutcome] = useState<Json>(null);
  const [waiver, setWaiver] = useState(false);
  const [w, setW] = useState({ type: "merit", requested_amount: "", reason: "" });
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading />;
  const cur = data.invoices[0];

  const open = (inv: Json) => { setPay(inv); setPaymentOutcome(null); setKey(uid()); };
  const submit = async (outcome: "success" | "failure") => {
    const r = await run(() => post("/api/student/fees/pay", { invoice_id: pay.invoice_id, channel, outcome, idempotency_key: outcome === "success" ? key : uid() }));
    if (r) { setPaymentOutcome(r); reload(); }
  };
  const sendWaiver = async () => {
    const r = await run(() => post("/api/student/fees/waivers", { ...w, requested_amount: Number(w.requested_amount) }), "Waiver request submitted");
    if (r) { setWaiver(false); setW({ type: "merit", requested_amount: "", reason: "" }); reload(); }
  };

  return (
    <>
      <PageHead title="Fees" sub="Invoices, payments, receipts and waiver requests."
        actions={<button className="btn" onClick={() => setWaiver(true)} type="button">Request waiver / scholarship</button>} />
      <Notice tone="warn">{data.notice}</Notice>
      {cur ? (
        <div className="grid g4">
          <Stat label={`Invoice ${cur.term}`} value={fmt.inr(cur.amount_due)} hint={<StatusChip status={cur.status} />} />
          <Stat label="Paid" value={fmt.inr(cur.amount_paid)} />
          <Stat label="Waived" value={fmt.inr(cur.amount_waived)} />
          <Stat label="Balance" value={fmt.inr(cur.balance)} tone={cur.status === "overdue" ? "accent" : undefined} hint={`Due ${fmt.date(cur.due_date)}`} />
        </div>
      ) : null}
      <div className="grid g2">
        <Card title="Invoices">
          <ul className="list">{data.invoices.map((i: Json) => (
            <li key={i.invoice_id} className="stack tight">
              <div className="row between"><strong className="mono">{i.term}</strong><StatusChip status={i.status} /></div>
              <div className="row small">{Object.entries(i.components || {}).map(([k, v]) => <span key={k} className="chip outline">{fmt.title(k)} {fmt.inr(v as number)}</span>)}</div>
              <div className="row between"><span className="small muted">Balance <span className="mono">{fmt.inr(i.balance)}</span> · due {fmt.date(i.due_date)}</span>
                {i.balance > 0 ? <button className={`btn sm ${i.status === "overdue" ? "accent" : "primary"}`} onClick={() => open(i)} type="button">Pay {fmt.inr(i.balance)}</button> : null}</div>
            </li>))}</ul>
        </Card>
        <Card title="Payments">
          {data.payments.length === 0 ? <p className="muted small">No payments yet.</p> : (
            <table className="t compact"><thead><tr><th>Date</th><th>Reference</th><th className="num">Amount</th><th>Status</th><th /></tr></thead>
              <tbody>{data.payments.map((p: Json) => (
                <tr key={p.payment_id}><td className="small">{fmt.date(p.paid_on)}</td><td className="mono small">{p.reference}</td><td className="num">{fmt.inr(p.amount)}</td>
                  <td><StatusChip status={p.status} />{p.simulated ? <span className="chip outline" style={{ marginLeft: 4 }}>Simulated</span> : null}</td>
                  <td>{["success", "verified"].includes(p.status) ? <a className="btn sm ghost" href={`/api/student/fees/payments/${p.payment_id}/receipt.pdf`}><Download size={14} />Receipt</a> : null}</td></tr>))}</tbody></table>
          )}
        </Card>
      </div>
      <Card title="Waiver and scholarship requests">
        {data.waivers.length === 0 ? <p className="muted small">No requests yet.</p> : (
          <ul className="list">{data.waivers.map((x: Json) => (
            <li key={x.waiver_id} className="stack tight"><div className="row between"><span><strong>{fmt.title(x.type)}</strong> · {fmt.inr(x.requested_amount)} · {x.term}</span><StatusChip status={x.status} /></div>
              <span className="small text-2">{x.reason}</span>{x.remarks ? <span className="small">Remarks: <em>{x.remarks}</em></span> : null}</li>))}</ul>
        )}
      </Card>

      {pay ? (
        <Modal title="Pay fees (simulated)" onClose={() => setPay(null)}>
          {paymentOutcome ? (
            <div className="stack">
              {paymentOutcome.payment.status === "success" ? (
                <Notice tone="ok">Payment successful. Reference <span className="mono">{paymentOutcome.payment.reference}</span>. Invoice is now <strong>{paymentOutcome.invoice.status}</strong>.</Notice>
              ) : (
                <Notice tone="danger">The simulated payment failed. Nothing was charged and your balance is unchanged. You can try again.</Notice>
              )}
              <div className="row">
                {paymentOutcome.payment.status === "success" ? <a className="btn primary" href={`/api/student/fees/payments/${paymentOutcome.payment.payment_id}/receipt.pdf`}><Download size={16} />Download receipt (test mode)</a>
                  : <button className="btn primary" onClick={() => { setPaymentOutcome(null); setKey(uid()); }} type="button">Try again</button>}
                <button className="btn" onClick={() => setPay(null)} type="button">Close</button>
              </div>
            </div>
          ) : (
            <div className="stack">
              <div className="row between"><span>Invoice {pay.term}</span><span className="mono" style={{ fontSize: 22 }}>{fmt.inr(pay.balance)}</span></div>
              <Field label="Payment method">
                <div className="row">{CH.map((c) => <button key={c.id} className={`btn ${channel === c.id ? "primary" : ""}`} onClick={() => setChannel(c.id)} type="button">{c.icon}{c.label}</button>)}</div>
              </Field>
              <Notice>The payment gateway is in test mode: no UPI ID, card number, OTP or bank details are collected. Choose an outcome to see how each gateway response is handled.</Notice>
              <div className="row">
                <button className="btn primary" disabled={busy} onClick={() => submit("success")} type="button">Simulate success</button>
                <button className="btn" disabled={busy} onClick={() => submit("failure")} type="button">Simulate failure</button>
              </div>
            </div>
          )}
        </Modal>
      ) : null}

      {waiver ? (
        <Modal title="Request a waiver or scholarship" onClose={() => setWaiver(false)}>
          <Field label="Type"><select className="input" value={w.type} onChange={(e) => setW({ ...w, type: e.target.value })}>
            {["merit", "need", "sports", "sibling", "other"].map((t) => <option key={t} value={t}>{fmt.title(t)}</option>)}</select></Field>
          <Field label="Amount requested (₹)" hint={cur ? `Up to the outstanding balance ${fmt.inr(cur.balance)}` : undefined}>
            <input className="input mono" inputMode="numeric" value={w.requested_amount} onChange={(e) => setW({ ...w, requested_amount: e.target.value.replace(/[^\d.]/g, "") })} /></Field>
          <Field label="Reason (at least 20 characters)"><textarea className="input" value={w.reason} maxLength={1000} onChange={(e) => setW({ ...w, reason: e.target.value })} /></Field>
          <div className="row"><button className="btn primary" disabled={busy || w.reason.length < 20 || !w.requested_amount} onClick={sendWaiver} type="button">Submit request</button></div>
        </Modal>
      ) : null}
    </>
  );
}
