"""Fee payment loop (BLUEPRINT §10a). Simulated only: no card, UPI or bank data is collected or stored."""
from __future__ import annotations

import io
import secrets
import string
from datetime import date, datetime

from fastapi import HTTPException
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..authz.scope import NOT_FOUND, Scope
from ..models import FeeInvoice, FeePayment, FeeWaiver, Student
from ..seed.catalog import INSTITUTE
from .audit import activity, audit
from .fmt import inr

SIM_CHANNELS = {"sim_upi": "UPI", "sim_card": "CARD", "sim_challan": "CHLN"}
OFFLINE_CHANNELS = {"offline_cash": "CASH", "offline_dd": "DD", "offline_neft": "NEFT"}


def _ref(channel: str) -> str:
    tag = {**SIM_CHANNELS, **OFFLINE_CHANNELS}[channel]
    pre = "SIM" if channel in SIM_CHANNELS else "OFF"
    return f"{pre}-{tag}-{date.today():%Y%m%d}-" + "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))


def balance(inv: FeeInvoice) -> float:
    return round(max(0.0, inv.amount_due - inv.amount_waived - inv.amount_paid), 2)


def refresh_status(inv: FeeInvoice, today: date | None = None) -> None:
    today = today or date.today()
    bal = balance(inv)
    if bal <= 0:
        inv.status = "waived" if inv.amount_paid == 0 and inv.amount_waived > 0 else "paid"
    elif inv.due_date < today:
        inv.status = "overdue"
    elif inv.amount_waived > 0:
        inv.status = "partially_waived"
    else:
        inv.status = "pending"


def refresh_all(db: Session) -> int:
    n = 0
    for inv in db.scalars(select(FeeInvoice).where(FeeInvoice.status.in_(("pending", "partially_waived")))):
        before = inv.status
        refresh_status(inv)
        n += inv.status != before
    db.commit()
    return n


def invoice_dict(inv: FeeInvoice) -> dict:
    return {"invoice_id": inv.id, "term": inv.term.code, "amount_due": inv.amount_due, "amount_paid": inv.amount_paid,
            "amount_waived": inv.amount_waived, "balance": balance(inv), "due_date": inv.due_date.isoformat(),
            "status": inv.status, "components": inv.components_json}


def payment_dict(p: FeePayment) -> dict:
    return {"payment_id": p.id, "invoice_id": p.invoice_id, "amount": p.amount, "channel": p.channel, "source": p.source,
            "status": p.status, "reference": p.reference, "paid_on": p.paid_on.isoformat() if p.paid_on else None,
            "simulated": p.source == "student_simulated", "verified_at": p.verified_at.isoformat() if p.verified_at else None}


def pay_simulated(db: Session, scope: Scope, student: Student, invoice_id: int, channel: str, outcome: str, key: str) -> FeePayment:
    if channel not in SIM_CHANNELS:
        raise HTTPException(400, "Choose UPI, Card or Challan")
    if not key or len(key) > 64:
        raise HTTPException(400, "Missing idempotency key")
    existing = db.scalar(select(FeePayment).where(FeePayment.idempotency_key == key))
    if existing is not None:
        if existing.invoice.student_id != student.id:
            raise NOT_FOUND
        return existing  # repeat of the same click: never charge twice
    inv = db.get(FeeInvoice, invoice_id)
    if inv is None or inv.student_id != student.id:
        raise NOT_FOUND
    if inv.status not in ("pending", "overdue", "partially_waived"):
        raise HTTPException(400, "This invoice has nothing left to pay")
    amount = balance(inv)
    ok = outcome == "success"
    p = FeePayment(invoice_id=inv.id, amount=amount, channel=channel, source="student_simulated",
                   status="success" if ok else "failed", reference=_ref(channel), idempotency_key=key)
    db.add(p)
    if ok:
        inv.amount_paid = round(inv.amount_paid + amount, 2)
        refresh_status(inv)
        activity(db, student.user_id, "fee_paid", 5)
    audit(db, scope, "fee.pay_simulated", "invoice", inv.id, outcome=outcome, channel=channel)
    db.commit()
    return p


def record_offline(db: Session, scope: Scope, invoice_id: int, amount: float, channel: str, reference: str | None) -> FeePayment:
    if channel not in OFFLINE_CHANNELS:
        raise HTTPException(400, "Channel must be cash, DD or NEFT")
    inv = db.get(FeeInvoice, invoice_id)
    if inv is None:
        raise NOT_FOUND
    if amount <= 0 or amount > balance(inv) + 0.01:
        raise HTTPException(400, f"Amount must be between 1 and the balance ({inr(balance(inv))})")
    ref = (reference or "").strip()[:30] or _ref(channel)
    if db.scalar(select(FeePayment.id).where(FeePayment.reference == ref)):
        raise HTTPException(409, "A payment with this reference already exists")
    p = FeePayment(invoice_id=inv.id, amount=round(amount, 2), channel=channel, source="admin_recorded",
                   status="pending_verification", reference=ref, recorded_by=scope.principal.user_id)
    db.add(p)
    audit(db, scope, "fee.record_offline", "invoice", inv.id, amount=amount, channel=channel)
    db.commit()
    return p


def verify(db: Session, scope: Scope, payment_id: int) -> FeePayment:
    p = db.get(FeePayment, payment_id)
    if p is None:
        raise NOT_FOUND
    if p.status != "pending_verification":
        raise HTTPException(400, "Only payments awaiting verification can be verified")
    p.status = "verified"
    p.verified_by = scope.principal.user_id
    p.verified_at = datetime.now()
    inv = p.invoice
    inv.amount_paid = round(inv.amount_paid + p.amount, 2)
    refresh_status(inv)
    audit(db, scope, "fee.verify", "payment", p.id)
    db.commit()
    return p


def decide_waiver(db: Session, scope: Scope, waiver_id: int, decision: str, remarks: str, amount: float | None) -> FeeWaiver:
    w = db.get(FeeWaiver, waiver_id)
    if w is None:
        raise NOT_FOUND
    if w.status != "submitted":
        raise HTTPException(400, "This application has already been decided")
    if decision not in ("approved", "rejected"):
        raise HTTPException(400, "Decision must be approved or rejected")
    if not remarks or len(remarks.strip()) < 5:
        raise HTTPException(400, "Remarks are required for every decision")
    w.status, w.remarks, w.reviewer_id, w.decided_at = decision, remarks.strip()[:500], scope.principal.user_id, datetime.now()
    if decision == "approved":
        inv = db.scalar(select(FeeInvoice).where(FeeInvoice.student_id == w.student_id, FeeInvoice.term_id == w.term_id))
        if inv is not None:
            grant = min(amount or w.requested_amount, inv.amount_due - inv.amount_paid - inv.amount_waived)
            inv.amount_waived = round(inv.amount_waived + max(0.0, grant), 2)
            refresh_status(inv)
    audit(db, scope, f"waiver.{decision}", "waiver", w.id)
    db.commit()
    return w


def receipt_pdf(p: FeePayment, student: Student) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    c.saveState()
    c.setFillColor(colors.Color(0.66, 0.31, 0.13, alpha=0.12))
    c.setFont("Helvetica-Bold", 46)
    c.translate(w / 2, h / 2)
    c.rotate(35)
    c.drawCentredString(0, 0, "DEMO RECEIPT")
    c.setFont("Helvetica-Bold", 20)
    c.drawCentredString(0, -36, "SIMULATED PAYMENT — NO MONEY MOVED")
    c.restoreState()
    c.setFillColor(colors.HexColor("#1F2620"))
    c.setFont("Helvetica-Bold", 16)
    c.drawString(20 * mm, h - 25 * mm, INSTITUTE)
    c.setFont("Helvetica", 11)
    c.drawString(20 * mm, h - 32 * mm, "Fee payment receipt (demo)")
    rows = [("Student", f"{student.user.name} ({student.roll_no})"), ("Department", student.department.name),
            ("Term", p.invoice.term.code), ("Amount", f"Rs {p.amount:,.2f}"),
            ("Channel", {"sim_upi": "UPI (simulated)", "sim_card": "Card (simulated)", "sim_challan": "Challan (simulated)"}.get(p.channel, p.channel)),
            ("Reference", p.reference), ("Status", p.status), ("Date", p.paid_on.strftime("%d %b %Y %H:%M") if p.paid_on else "")]
    y = h - 50 * mm
    for k, v in rows:
        c.setFont("Helvetica-Bold", 11)
        c.drawString(20 * mm, y, k)
        c.setFont("Helvetica", 11)
        c.drawString(65 * mm, y, str(v))
        y -= 9 * mm
    c.setFont("Helvetica-Oblique", 9)
    c.drawString(20 * mm, 20 * mm, "This is a demonstration receipt generated by Campus OS. It is not proof of payment.")
    c.showPage()
    c.save()
    return buf.getvalue()
