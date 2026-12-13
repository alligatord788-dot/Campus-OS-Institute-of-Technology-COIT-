"""Relational data model (BLUEPRINT §7)."""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    JSON, Boolean, CheckConstraint, Date, DateTime, Float, ForeignKey, Integer, LargeBinary,
    String, Text, UniqueConstraint, func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

Now = func.now()


# ---------------------------------------------------------------- identity & organisation
class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(16))
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)
    __table_args__ = (CheckConstraint("role in ('admin','faculty','student')", name="ck_user_role"),)


class Department(Base):
    __tablename__ = "departments"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(8), unique=True)
    name: Mapped[str] = mapped_column(String(80))


class Batch(Base):
    __tablename__ = "batches"
    id: Mapped[int] = mapped_column(primary_key=True)
    admission_year: Mapped[int] = mapped_column(Integer, unique=True)
    label: Mapped[str] = mapped_column(String(20))


class Program(Base):
    __tablename__ = "programs"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(12), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    duration_semesters: Mapped[int] = mapped_column(Integer, default=8)


class Student(Base):
    __tablename__ = "students"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    roll_no: Mapped[str] = mapped_column(String(16), unique=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), index=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("batches.id"), index=True)
    program_id: Mapped[int] = mapped_column(ForeignKey("programs.id"))
    current_semester: Mapped[int] = mapped_column(Integer)
    interests_json: Mapped[list] = mapped_column(JSON, default=list)
    skills_json: Mapped[list] = mapped_column(JSON, default=list)
    career_goal: Mapped[str | None] = mapped_column(String(80), nullable=True)
    prep_level: Mapped[int] = mapped_column(Integer, default=3)
    profile_updated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    user: Mapped[User] = relationship()
    department: Mapped[Department] = relationship()
    batch: Mapped[Batch] = relationship()
    __table_args__ = (CheckConstraint("prep_level between 1 and 5", name="ck_prep"),)


class Faculty(Base):
    __tablename__ = "faculty"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"))
    designation: Mapped[str] = mapped_column(String(60))
    lab: Mapped[str | None] = mapped_column(String(80), nullable=True)
    user: Mapped[User] = relationship()
    department: Mapped[Department] = relationship()


class Admin(Base):
    __tablename__ = "admins"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    title: Mapped[str] = mapped_column(String(60))
    user: Mapped[User] = relationship()


# ---------------------------------------------------------------- courses & teaching
class Course(Base):
    __tablename__ = "courses"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(12), unique=True)
    title: Mapped[str] = mapped_column(String(120))
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"))
    credits: Mapped[int] = mapped_column(Integer, default=4)
    semester_level: Mapped[int] = mapped_column(Integer)
    is_lab: Mapped[bool] = mapped_column(Boolean, default=False)
    skills_json: Mapped[list] = mapped_column(JSON, default=list)
    topics_json: Mapped[list] = mapped_column(JSON, default=list)
    description: Mapped[str] = mapped_column(Text, default="")
    ltp: Mapped[str] = mapped_column(String(10), default="3-1-0")
    prerequisites_json: Mapped[list] = mapped_column(JSON, default=list)
    category: Mapped[str] = mapped_column(String(20), default="Programme core")
    department: Mapped[Department] = relationship()


class Term(Base):
    __tablename__ = "terms"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(12), unique=True)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False)


class Offering(Base):
    __tablename__ = "course_offerings"
    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), index=True)
    term_id: Mapped[int] = mapped_column(ForeignKey("terms.id"), index=True)
    section: Mapped[str] = mapped_column(String(4), default="A")
    course: Mapped[Course] = relationship()
    term: Mapped[Term] = relationship()
    __table_args__ = (UniqueConstraint("course_id", "term_id", "section"),)


class TeachingAssignment(Base):
    __tablename__ = "teaching_assignments"
    id: Mapped[int] = mapped_column(primary_key=True)
    offering_id: Mapped[int] = mapped_column(ForeignKey("course_offerings.id"), index=True)
    faculty_id: Mapped[int] = mapped_column(ForeignKey("faculty.id"), index=True)
    role: Mapped[str] = mapped_column(String(16), default="instructor")
    __table_args__ = (UniqueConstraint("offering_id", "faculty_id"),
                      CheckConstraint("role in ('instructor','co_instructor')", name="ck_ta_role"))


class Enrollment(Base):
    __tablename__ = "enrollments"
    id: Mapped[int] = mapped_column(primary_key=True)
    offering_id: Mapped[int] = mapped_column(ForeignKey("course_offerings.id"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    status: Mapped[str] = mapped_column(String(12), default="enrolled")
    __table_args__ = (UniqueConstraint("offering_id", "student_id"),
                      CheckConstraint("status in ('enrolled','dropped','completed')", name="ck_enr_status"))


# ---------------------------------------------------------------- attendance
class AttendanceSession(Base):
    __tablename__ = "attendance_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    offering_id: Mapped[int] = mapped_column(ForeignKey("course_offerings.id"), index=True)
    session_date: Mapped[date] = mapped_column(Date)
    slot: Mapped[int] = mapped_column(Integer, default=1)
    method: Mapped[str] = mapped_column(String(8), default="manual")
    qr_code: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    __table_args__ = (UniqueConstraint("offering_id", "session_date", "slot"),
                      CheckConstraint("method in ('manual','csv','qr','face')", name="ck_att_method"))


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("attendance_sessions.id", ondelete="CASCADE"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    status: Mapped[str] = mapped_column(String(8), default="present")
    __table_args__ = (UniqueConstraint("session_id", "student_id"),
                      CheckConstraint("status in ('present','absent','late','excused')", name="ck_att_status"))


class FaceDescriptor(Base):
    __tablename__ = "face_descriptors"
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    descriptor: Mapped[bytes] = mapped_column(LargeBinary)  # 128 x float32, never images
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)


# ---------------------------------------------------------------- assessment & grading
class Assessment(Base):
    __tablename__ = "assessments"
    id: Mapped[int] = mapped_column(primary_key=True)
    offering_id: Mapped[int] = mapped_column(ForeignKey("course_offerings.id"), index=True)
    name: Mapped[str] = mapped_column(String(60))
    type: Mapped[str] = mapped_column(String(12))
    max_marks: Mapped[float] = mapped_column(Float)
    weight_pct: Mapped[float] = mapped_column(Float)
    held_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    __table_args__ = (CheckConstraint("max_marks > 0", name="ck_max"),
                      CheckConstraint("type in ('quiz','assignment','lab','midsem','endsem','project')", name="ck_asmt_type"))


class AssessmentScore(Base):
    __tablename__ = "assessment_scores"
    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id", ondelete="CASCADE"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    excused: Mapped[bool] = mapped_column(Boolean, default=False)
    __table_args__ = (UniqueConstraint("assessment_id", "student_id"),)


class GradingCurve(Base):
    __tablename__ = "grading_curves"
    id: Mapped[int] = mapped_column(primary_key=True)
    offering_id: Mapped[int] = mapped_column(ForeignKey("course_offerings.id"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    bands_json: Mapped[list] = mapped_column(JSON)
    abs_fail_pct: Mapped[float] = mapped_column(Float, default=35.0)
    status: Mapped[str] = mapped_column(String(10), default="draft")
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    __table_args__ = (UniqueConstraint("offering_id", "version"),)


class FinalGrade(Base):
    __tablename__ = "final_grades"
    id: Mapped[int] = mapped_column(primary_key=True)
    offering_id: Mapped[int] = mapped_column(ForeignKey("course_offerings.id"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    curve_id: Mapped[int | None] = mapped_column(ForeignKey("grading_curves.id"), nullable=True)
    total_pct: Mapped[float] = mapped_column(Float)
    rank_in_class: Mapped[int | None] = mapped_column(Integer, nullable=True)
    grade_label: Mapped[str] = mapped_column(String(4))
    grade_point: Mapped[float] = mapped_column(Float)
    # summary features kept for historical offerings (feed the predictor's training set)
    attendance_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    early_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    internal_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    prep_level: Mapped[int | None] = mapped_column(Integer, nullable=True)
    prior_cgpa: Mapped[float | None] = mapped_column(Float, nullable=True)
    __table_args__ = (UniqueConstraint("offering_id", "student_id"),)


# ---------------------------------------------------------------- fees
class FeeInvoice(Base):
    __tablename__ = "fee_invoices"
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    term_id: Mapped[int] = mapped_column(ForeignKey("terms.id"))
    amount_due: Mapped[float] = mapped_column(Float)
    amount_paid: Mapped[float] = mapped_column(Float, default=0)
    amount_waived: Mapped[float] = mapped_column(Float, default=0)
    due_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(18), default="pending")
    components_json: Mapped[dict] = mapped_column(JSON, default=dict)
    term: Mapped[Term] = relationship()
    __table_args__ = (UniqueConstraint("student_id", "term_id"),
                      CheckConstraint("status in ('paid','pending','overdue','waived','partially_waived')", name="ck_inv"))


class FeePayment(Base):
    __tablename__ = "fee_payments"
    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("fee_invoices.id"), index=True)
    amount: Mapped[float] = mapped_column(Float)
    channel: Mapped[str] = mapped_column(String(14))
    source: Mapped[str] = mapped_column(String(18))
    status: Mapped[str] = mapped_column(String(22))
    reference: Mapped[str] = mapped_column(String(40), unique=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    paid_on: Mapped[datetime] = mapped_column(DateTime, server_default=Now)
    recorded_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    verified_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    invoice: Mapped[FeeInvoice] = relationship()
    __table_args__ = (
        CheckConstraint("channel in ('sim_upi','sim_card','sim_challan','offline_cash','offline_dd','offline_neft')", name="ck_pay_ch"),
        CheckConstraint("source in ('student_simulated','admin_recorded')", name="ck_pay_src"),
        CheckConstraint("status in ('success','failed','pending_verification','verified')", name="ck_pay_status"),
    )


class FeeWaiver(Base):
    __tablename__ = "fee_waivers"
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    term_id: Mapped[int] = mapped_column(ForeignKey("terms.id"))
    type: Mapped[str] = mapped_column(String(20))
    requested_amount: Mapped[float] = mapped_column(Float)
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(10), default="submitted")
    reviewer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    __table_args__ = (
        CheckConstraint("type in ('merit','need_based','sports','sc_st_scholarship','other')", name="ck_waiver_type"),
        CheckConstraint("status in ('submitted','approved','rejected')", name="ck_waiver_status"),
    )


# ---------------------------------------------------------------- feedback (anonymous)
class FeedbackSubmission(Base):
    """Proves one submission per student per offering. Deliberately NOT linked to content."""
    __tablename__ = "feedback_submissions"
    id: Mapped[int] = mapped_column(primary_key=True)
    offering_id: Mapped[int] = mapped_column(ForeignKey("course_offerings.id"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    submitted_on: Mapped[date] = mapped_column(Date)
    __table_args__ = (UniqueConstraint("offering_id", "student_id"),)


class CourseFeedback(Base):
    """Anonymous content: no student id, no timestamp finer than the term."""
    __tablename__ = "course_feedback"
    id: Mapped[int] = mapped_column(primary_key=True)
    offering_id: Mapped[int] = mapped_column(ForeignKey("course_offerings.id"), index=True)
    term_id: Mapped[int] = mapped_column(ForeignKey("terms.id"))
    ratings_json: Mapped[dict] = mapped_column(JSON)
    comment: Mapped[str] = mapped_column(Text, default="")
    sentiment_label: Mapped[str] = mapped_column(String(10))
    sentiment_score: Mapped[float] = mapped_column(Float)


class FeedbackSummary(Base):
    __tablename__ = "feedback_summaries"
    id: Mapped[int] = mapped_column(primary_key=True)
    offering_id: Mapped[int] = mapped_column(ForeignKey("course_offerings.id"), index=True)
    n_responses: Mapped[int] = mapped_column(Integer)
    summary_json: Mapped[dict] = mapped_column(JSON)
    model: Mapped[str] = mapped_column(String(80))
    degraded: Mapped[bool] = mapped_column(Boolean, default=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)


# ---------------------------------------------------------------- opportunities
class Opportunity(Base):
    __tablename__ = "opportunities"
    id: Mapped[int] = mapped_column(primary_key=True)
    type: Mapped[str] = mapped_column(String(22))
    title: Mapped[str] = mapped_column(String(140))
    description: Mapped[str] = mapped_column(Text)
    organisation: Mapped[str] = mapped_column(String(120))
    posted_by_role: Mapped[str] = mapped_column(String(8))
    posted_by_id: Mapped[int] = mapped_column(Integer, index=True)  # faculty.id or admins.id
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id"), nullable=True)
    eligible_departments_json: Mapped[list] = mapped_column(JSON, default=list)  # empty = all
    eligible_batches_json: Mapped[list] = mapped_column(JSON, default=list)
    min_cgpa: Mapped[float] = mapped_column(Float, default=0)
    skills_required_json: Mapped[list] = mapped_column(JSON, default=list)
    stipend_or_ctc: Mapped[str] = mapped_column(String(60), default="")
    credit_option: Mapped[bool] = mapped_column(Boolean, default=False)
    location: Mapped[str] = mapped_column(String(80), default="")
    mode: Mapped[str] = mapped_column(String(8), default="onsite")
    deadline: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(8), default="open")
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)
    __table_args__ = (
        CheckConstraint("type in ('campus_research','campus_lab','campus_ta','corporate_internship','corporate_job')", name="ck_opp_type"),
        CheckConstraint("posted_by_role in ('admin','faculty')", name="ck_opp_role"),
        CheckConstraint("mode in ('onsite','remote','hybrid')", name="ck_opp_mode"),
        CheckConstraint("status in ('draft','open','closed')", name="ck_opp_status"),
    )


class Application(Base):
    __tablename__ = "applications"
    id: Mapped[int] = mapped_column(primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    resume_id: Mapped[int | None] = mapped_column(ForeignKey("resumes.id"), nullable=True)
    cover_note: Mapped[str] = mapped_column(String(500), default="")
    match_score: Mapped[int] = mapped_column(Integer, default=0)
    match_breakdown_json: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(12), default="applied")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now, onupdate=Now)
    opportunity: Mapped[Opportunity] = relationship()
    student: Mapped[Student] = relationship()
    __table_args__ = (UniqueConstraint("opportunity_id", "student_id"),
                      CheckConstraint("status in ('applied','shortlisted','interview','accepted','rejected','withdrawn')", name="ck_app_status"))


class ApplicationEvent(Base):
    __tablename__ = "application_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), index=True)
    from_status: Mapped[str | None] = mapped_column(String(12), nullable=True)
    to_status: Mapped[str] = mapped_column(String(12))
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    note: Mapped[str] = mapped_column(String(300), default="")
    at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)


# ---------------------------------------------------------------- AI features
class Resume(Base):
    __tablename__ = "resumes"
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    filename: Mapped[str] = mapped_column(String(160))
    text: Mapped[str] = mapped_column(Text)
    parsed_json: Mapped[dict] = mapped_column(JSON, default=dict)
    skills_json: Mapped[list] = mapped_column(JSON, default=list)
    ats_score: Mapped[int] = mapped_column(Integer, default=0)
    analysis_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)


class LearningPath(Base):
    __tablename__ = "learning_paths"
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    horizon: Mapped[str] = mapped_column(String(6))
    goal: Mapped[str] = mapped_column(String(200))
    target_offering_id: Mapped[int | None] = mapped_column(ForeignKey("course_offerings.id"), nullable=True)
    opportunity_id: Mapped[int | None] = mapped_column(ForeignKey("opportunities.id"), nullable=True)
    plan_json: Mapped[dict] = mapped_column(JSON)
    degraded: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    path_id: Mapped[int] = mapped_column(ForeignKey("learning_paths.id"))
    score_pct: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)


class Interview(Base):
    __tablename__ = "interviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    opportunity_id: Mapped[int | None] = mapped_column(ForeignKey("opportunities.id"), nullable=True)
    role: Mapped[str] = mapped_column(String(80))
    mode: Mapped[str] = mapped_column(String(6), default="text")
    transcript_json: Mapped[list] = mapped_column(JSON, default=list)
    rubric_json: Mapped[dict] = mapped_column(JSON, default=dict)
    overall: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(10), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)


class Prediction(Base):
    __tablename__ = "predictions"
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    offering_id: Mapped[int] = mapped_column(ForeignKey("course_offerings.id"), index=True)
    model_version: Mapped[str] = mapped_column(String(40))
    predicted_pct: Mapped[float] = mapped_column(Float)
    band: Mapped[str] = mapped_column(String(10))
    factors_json: Mapped[list] = mapped_column(JSON, default=list)
    prep_level: Mapped[int] = mapped_column(Integer, default=3)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)


class ModelVersion(Base):
    __tablename__ = "model_versions"
    id: Mapped[int] = mapped_column(primary_key=True)
    version: Mapped[str] = mapped_column(String(40), unique=True)
    kind: Mapped[str] = mapped_column(String(20))  # early | full | benchmark
    algorithm: Mapped[str] = mapped_column(String(40))
    metrics_json: Mapped[dict] = mapped_column(JSON)
    data_hash: Mapped[str] = mapped_column(String(16))
    eval_set_hash: Mapped[str] = mapped_column(String(16))
    is_champion: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)


class DriftReport(Base):
    __tablename__ = "drift_reports"
    id: Mapped[int] = mapped_column(primary_key=True)
    model_version: Mapped[str] = mapped_column(String(40))
    features_json: Mapped[list] = mapped_column(JSON)
    any_drift: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)


# ---------------------------------------------------------------- admission
class Applicant(Base):
    __tablename__ = "applicants"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    exam: Mapped[str] = mapped_column(String(6))
    rank: Mapped[int] = mapped_column(Integer)
    category: Mapped[str] = mapped_column(String(16))
    gender_pool: Mapped[str] = mapped_column(String(40))
    home_state: Mapped[str] = mapped_column(String(40))
    preferences_json: Mapped[list] = mapped_column(JSON, default=list)


# ---------------------------------------------------------------- motivation & ops
class ActivityLog(Base):
    __tablename__ = "activity_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    xp: Mapped[int] = mapped_column(Integer, default=0)
    occurred_on: Mapped[date] = mapped_column(Date, index=True)


class Rating(Base):
    __tablename__ = "ratings"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    rating: Mapped[float] = mapped_column(Float, default=1200)
    tasks_done: Mapped[int] = mapped_column(Integer, default=0)


class Badge(Base):
    __tablename__ = "badges"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    badge_id: Mapped[str] = mapped_column(String(30))
    earned_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)
    __table_args__ = (UniqueConstraint("user_id", "badge_id"),)


class LlmCache(Base):
    __tablename__ = "llm_cache"
    id: Mapped[int] = mapped_column(primary_key=True)
    feature: Mapped[str] = mapped_column(String(40))
    prompt_hash: Mapped[str] = mapped_column(String(64))
    schema_version: Mapped[str] = mapped_column(String(16))
    response_json: Mapped[dict] = mapped_column(JSON)
    provider: Mapped[str] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)
    __table_args__ = (UniqueConstraint("feature", "prompt_hash", "schema_version"),)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    role: Mapped[str] = mapped_column(String(10))
    action: Mapped[str] = mapped_column(String(60))
    target_type: Mapped[str] = mapped_column(String(30))
    target_id: Mapped[str] = mapped_column(String(40))
    details_json: Mapped[dict] = mapped_column(JSON, default=dict)
    at: Mapped[datetime] = mapped_column(DateTime, server_default=Now, index=True)


# ---------------------------------------------------------------- institute content (public site)
class Setting(Base):
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    value_json: Mapped[dict] = mapped_column(JSON, default=dict)


class NewsItem(Base):
    __tablename__ = "news"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(160))
    summary: Mapped[str] = mapped_column(String(400))
    body: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(20), default="campus")
    published_on: Mapped[date] = mapped_column(Date, index=True)
    pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(10), default="published")


class CalendarEvent(Base):
    __tablename__ = "calendar_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    academic_year: Mapped[str] = mapped_column(String(9), index=True)
    semester: Mapped[str] = mapped_column(String(20))
    kind: Mapped[str] = mapped_column(String(12))
    title: Mapped[str] = mapped_column(String(160))
    start: Mapped[date] = mapped_column(Date, index=True)
    end: Mapped[date | None] = mapped_column(Date, nullable=True)
    __table_args__ = (CheckConstraint("kind in ('teaching','exam','holiday','registration','break','event','deadline')", name="ck_cal_kind"),)


# ---------------------------------------------------------------- study materials, retrieval and study chat
class CourseMaterial(Base):
    __tablename__ = "course_materials"
    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), index=True)
    offering_id: Mapped[int | None] = mapped_column(ForeignKey("course_offerings.id"), nullable=True)
    kind: Mapped[str] = mapped_column(String(12))
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(String(500), default="")
    week: Mapped[int | None] = mapped_column(Integer, nullable=True)
    filename: Mapped[str] = mapped_column(String(160), default="")
    text: Mapped[str] = mapped_column(Text)
    uploaded_by: Mapped[int | None] = mapped_column(ForeignKey("faculty.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)
    __table_args__ = (CheckConstraint("kind in ('lecture','tutorial','practice','pyq','reference','lab')", name="ck_mat_kind"),)


class MaterialChunk(Base):
    __tablename__ = "material_chunks"
    id: Mapped[int] = mapped_column(primary_key=True)
    material_id: Mapped[int] = mapped_column(ForeignKey("course_materials.id", ondelete="CASCADE"), index=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), index=True)
    idx: Mapped[int] = mapped_column(Integer)
    heading: Mapped[str] = mapped_column(String(200), default="")
    text: Mapped[str] = mapped_column(Text)


class ChatThread(Base):
    __tablename__ = "chat_threads"
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    scope: Mapped[str] = mapped_column(String(10))  # course | path
    scope_ref: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(120), default="New conversation")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    thread_id: Mapped[int] = mapped_column(ForeignKey("chat_threads.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(10))
    text: Mapped[str] = mapped_column(Text)
    sources_json: Mapped[list] = mapped_column(JSON, default=list)
    ai_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=Now)


class AssessmentQuestion(Base):
    __tablename__ = "assessment_questions"
    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id", ondelete="CASCADE"), index=True)
    qno: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    max_marks: Mapped[float] = mapped_column(Float)
    topic: Mapped[str] = mapped_column(String(80), default="")
    model_answer: Mapped[str] = mapped_column(Text, default="")
    common_mistake: Mapped[str] = mapped_column(Text, default="")


# ---------------------------------------------------------------- campus life (score system)
class CampusActivity(Base):
    __tablename__ = "campus_activities"
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    category: Mapped[str] = mapped_column(String(12))
    title: Mapped[str] = mapped_column(String(160))
    level: Mapped[str] = mapped_column(String(14))
    result: Mapped[str] = mapped_column(String(14))
    points: Mapped[int] = mapped_column(Integer, default=0)
    occurred_on: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(10), default="verified")
    evidence: Mapped[str] = mapped_column(String(300), default="")
    decided_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    __table_args__ = (CheckConstraint("category in ('sports','cultural','technical','leadership')", name="ck_act_cat"),
                      CheckConstraint("status in ('pending','verified','rejected')", name="ck_act_status"))
