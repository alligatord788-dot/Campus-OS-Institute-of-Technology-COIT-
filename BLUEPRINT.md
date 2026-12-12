# BLUEPRINT — SVC Buildathon 2026 · Problem Statement 01

**AI-Powered Education & Career Intelligence Platform**
A three-role University Management and AI Intelligence System.
Working title: **Campus OS** (final name still open)
Organizer: SVC Tech AI Solutions Pvt. Ltd. — "Enterprise AI, Engineered for Outcomes"

Status: **PLANNING — LOCKED v1.2 (11 Dec 2026).** No application code is written until the owner sends `START BUILDING` on 13 Dec.

Changes in v1.2:
- Simulated student fee payment with receipts, plus admin-recorded offline payments.
- Admin management of corporate applicants, which feeds the placement funnel.
- Student profile editor.
- A shared, role-scoped Copilot endpoint.
- Fees and course feedback promoted to P0, to match the demo script.
- A repo-cleanliness rule: internal notes are kept in a git-ignored `.planning/` folder and enforced by a scanner (§16.8).

v1.1 introduced the three-role RBAC architecture, the relational schema and the Opportunities module.

---

## 0. Locked decisions

| Decision | Choice |
|---|---|
| Build window | **20 h solo sprint** inside SVC's 48 h window. Code freeze at **T+20 h**. Remaining 28 h for QA, docs, pitch and buffer |
| Product shape | **Three portals** (Admin/Placement Cell, Professor, Student) with strict RBAC. Each role sees only its own workspace |
| UI theme | **Studio Sage**, light and dark (`DESIGN_SYSTEM.md`) |
| Admission context | Indian. JoSAA (2024–26) and MCC (2024–25) reference data already in `data/reference/` |
| Stack | **Next.js (App Router, TypeScript) + FastAPI (Python) + SQLite** |
| LLM strategy | Multi-provider `LLMRouter`: schema-validated outputs, cache, static fallbacks |
| ML | Local scikit-learn; versioned registry; frozen evaluation set; PSI drift |
| Security | Zero-Leak policy (§16), copied verbatim into `CLAUDE.md` at `START BUILDING` |
| Originality | Originality policy (§17) |
| Repo cleanliness | Public and judge-facing artifacts mention only this project, its libraries and its public datasets. Internal notes stay in git-ignored `.planning/` (§16.8) |

---

## 1. What we are judged on, and what we submit

SVC requires:

- **Public GitHub repo**
- Live URL (expected) and demo video (optional)
- **One PDF or DOCX of at most 10 MB** with the 12 sections: Overview, Problem, Solution, Architecture, Tech & Tools, Methodology, AI/ML Models, Datasets, API Integrations, Screenshots, Challenges, Future Enhancements
- Optional ZIP (no `node_modules`, venvs or large datasets)
- An "original work" declaration

The 7 focus areas are starting points; covering all 7 isn't mandatory. We cover all 7 inside a believable university system, because SVC values production governance, privacy by design and measurable outcomes.

### The four things every judge must see

1. **It is a real institution, not a feature dump.** Three role logins, each with a clean workspace.
2. **Data isolation is provable.** The demo professor sees only her 3 courses. Typing another course's URL returns "You don't teach this course". The automated isolation tests are shown passing.
3. **It never breaks.** A live chaos test switches off the Gemini provider mid-demo and requests still succeed through the fallback chain.
4. **Real ML, governed.** Champion/challenger registry, frozen evaluation set, PSI drift, rollback, explainable risk factors.

---

## 2. Design principles

1. **Role-scoped by construction.** Scoping happens in the data-access layer, not only in the UI. No query for course data runs without a scope (§6).
2. **Deterministic numbers, generative words.** Scores (risk, ATS, match %, admission probability, grades, sentiment distribution, rating) come from code or local models. The LLM only explains, summarises or suggests.
3. **Reliable-LLM contract.** Typed request → Pydantic schema → validate → one repair retry → next provider → cache → static fallback. Raw provider errors never reach the UI.
4. **Local-first.** ML, grading, matching, gamification and 3D make no external calls.
5. **Privacy by design.**
   - Feedback is anonymous and shown only after k ≥ 5 responses (k-anonymity).
   - Face descriptors only, never images.
   - All demo people and companies are synthetic.
   - Every admin action is written to the audit log.
6. **One student, one context.** Predictions, resume, applications and course standing all feed the Unified Context Layer used by every AI feature.

---

## 3. The three portals

### 3.1 Admin / Placement Cell portal (institute-wide)

| Area | What it does | Tier |
|---|---|---|
| Overview | Institute KPIs: students by department × batch, attendance health, at-risk count, fee collection %, placement pipeline | P0 |
| Student & Batch Directory | Master table filterable by department, batch (2023–2026), program, risk band, fee status and CGPA. Drill into any student (read-only academic profile) | P0 |
| Faculty & Course Assignment | Faculty list by department. Assign or unassign faculty to course offerings per semester. Conflict warnings | P0 view / P1 edit |
| Fees & Waivers | Semester fee invoices (Paid, Pending, Overdue); **record and verify offline payments** (cash, DD, NEFT) with a reference; see students' simulated payments; waiver and scholarship queue with Approve or Reject plus mandatory remarks; department and batch summaries. **No real payment gateway** (§10a) | **P0** |
| AI Admission Assistant | Applicant evaluation against JoSAA (and MCC) closing-rank history: probability per branch, batch-level applicant analytics (expected cut-offs, seat-fill forecast) | P0 |
| Opportunities: Corporate Drives | Post and verify corporate internships and jobs with eligibility (department, batch, minimum CGPA). **View applicants per listing** (resume, CGPA, match %) and **update status** (Shortlist, Interview, Accept, Reject), using the same applicant component as the professor portal | **P0** |
| Placement Analytics | Funnel built from `application_events`: applied → shortlisted → interview → accepted, by department, batch and company | P1 (data from P0 status changes) |
| MLOps & Governance | Model registry (champion/challenger, CV table, frozen eval set), PSI and mean-shift drift (> 15% flag), rollback, institute-wide risk flags | P0 |
| Reliability | LLM router status, provider health, cache hit rate, **chaos toggle** | P0 |
| Audit Log | Every admin write: who, what, when | P0 (write) / P1 (viewer) |

### 3.2 Professor portal (strictly course-scoped)

**Isolation rule:** a professor can read or write only course offerings listed for them in `teaching_assignments`, and only students in `enrollments` for those offerings. Research postings are scoped to `opportunities.posted_by_id = me`.

| Area | What it does | Tier |
|---|---|---|
| My Courses | Cards for assigned offerings only (code, title, section, enrolled count, attendance %, at-risk count) | P0 |
| Attendance | Per-offering sessions: manual roll (one-tap Present/Absent), CSV import, QR session code; webcam face check-in | P0 manual, CSV, QR / P1 face |
| Marks & Assessments | Define assessments (quiz, mid-sem, lab, assignment, end-sem) with max marks and weight. Spreadsheet grid with live weighted total and % per student; CSV import | P0 |
| Relative Grading | Professor-configurable curve: percentile bands with grade points, absolute fail floor, live histogram preview, one-click **Publish** (locks and versions), CSV and PDF export (§8) | P0 |
| Course Feedback & Sentiment | Anonymous feedback for their offerings, released only when k ≥ 5. Local sentiment distribution plus an LLM summary (what students struggle with, what they appreciate, 3 teaching suggestions) | **P0** |
| Research & Lab Openings | Post or close on-campus research projects, TA roles and lab internships. See applicants **to their own postings only**: resume, CGPA, match %. Shortlist, Accept or Reject | P0 |
| Student drill-down | Only for students in their offerings: attendance, marks and risk for that course | P0 |

### 3.3 Student portal (personal hub)

| Area | What it does | Tier |
|---|---|---|
| Home | Today: classes, attendance alerts, risk card, next deadlines, streak and rank, Copilot entry | P0 |
| **Profile** | Edit interests, skills, career goal and preparation level (1–5). Saving rebuilds the student's context, so career matches, opportunity match % and predictions update live | **P0** |
| Academics | Enrolled courses; per-course attendance and marks; published grades; SGPA and CGPA | P0 |
| Performance Prediction | Course-wise predicted final % and band with top factors. Optional self-rated preparation level (1–5) as an input | P0 |
| Resume & ATS | Upload PDF or DOCX → ATS score, JD keyword gap, rewrite suggestions. ATS builder with clean export | P0 analyzer / P1 builder |
| Careers | Top-3 career paths (core, software, analytics, research…) from interests, enrolled courses and strengths; skill-gap matrix | P0 |
| Learning Paths (dual horizon) | **Long-term:** roadmap for placements, internships or a CGPA target. **Short-term:** sprint plan for an upcoming test or a weak course topic. Curated resources plus embedded quiz | P0 |
| Interview Prep | Resume- and role-aware mock interview (text; voice via Chrome Web Speech with typed fallback); rubric scoring | P0 text / P1 voice |
| **Opportunities** | On-Campus (research, TA, lab) and Off-Campus (corporate internships and jobs) tabs; AI Fit %; 1-click apply; **My Applications** tracker; "Prepare for this role" bridge (§9) | P0 |
| Fees | Invoice status; **simulated payment** (UPI, card or challan) for pending or overdue invoices, with transaction reference and a downloadable demo receipt; apply for waiver or scholarship; status and remarks | **P0** |
| Course Feedback | Submit anonymous feedback once per enrolled offering | **P0** |
| Copilot | Side panel on every page; doubts, concepts, guidance using live context; whitelisted actions. Shared endpoint, scoped per role (§10.5) | P1 |
| Motivation | Streak, heatmap, rating and rank, badges, leaderboard (global, campus, department) | P1 |
| Community | 3D Virtual Study Hall and forums | P2 |

### 3.4 Public (no login)

| Area | What it does | Tier |
|---|---|---|
| Landing | One screen: what it is, three proof points, demo role switcher | P0 |
| "Check your chances" | Applicant-facing JoSAA/NEET probability tool, the same engine as the admin assistant | P1 |

---

## 4. Navigation trees

```
/login                                  Demo Role Switcher (DEMO_MODE only): Admin · Prof. Chemical Eng (3 courses) · Student
/admin
  ├─ overview
  ├─ students            ?dept=&batch=&risk=&fee=      → /admin/students/[id]
  ├─ faculty             → /admin/faculty/[id]  (assignments per semester)
  ├─ courses             offerings by semester; assignment editor
  ├─ fees                invoices · payments (record/verify offline) · waivers queue · summaries
  ├─ admissions          applicant evaluator · batch analytics
  ├─ opportunities       corporate postings · verify → [id]/applicants (status updates)
  ├─ placements          funnel analytics
  ├─ mlops               registry · drift · rollback · risk flags
  ├─ reliability         router status · chaos toggle
  └─ audit
/faculty
  ├─ courses             my offerings only
  │   └─ [offeringId]
  │       ├─ attendance  sessions · roll · CSV · QR · face(P1)
  │       ├─ marks       assessments · grid
  │       ├─ grading     curve editor · histogram · publish · export
  │       ├─ feedback    (k ≥ 5) sentiment · AI summary
  │       └─ students/[id]
  └─ research            my postings → [postingId]/applicants
/student
  ├─ home
  ├─ academics           courses → [offeringId] (attendance, marks, grade, prediction)
  ├─ profile           interests · skills · career goal · prep level
  ├─ prediction
  ├─ resume
  ├─ careers
  ├─ learning            long-term · short-term
  ├─ interview           ?opportunityId= (JD preloaded)
  ├─ opportunities       on-campus · off-campus → [id]
  ├─ applications        My Applications tracker
  ├─ fees              invoices · pay (simulated) · receipts · waivers
  ├─ feedback
  ├─ leaderboard
  └─ campus              3D hall (P2)
Global (all roles): Copilot panel (Ctrl+K) → POST /api/copilot/chat · theme toggle · role badge · sign out
```

Next.js middleware redirects any authenticated user away from another role's tree. The API enforces the same rules independently (§6).

---

## 5. System architecture

```
Browser ─ Next.js (App Router, TS, Studio Sage tokens)
          ├─ role layouts: /admin /faculty /student (+ middleware role guard)
          └─ local-only: face-api descriptors (P1) · Web Speech · R3F scene (P2)
   │ httpOnly JWT cookie
Next.js server route handlers ── proxy only, holds BACKEND_URL (no API keys)
   │
FastAPI
  ├─ auth/        login, JWT (role + subject id), argon2, demo switcher (DEMO_MODE)
  ├─ authz/       Scope resolver + per-role dependencies (§6)
  ├─ domains/
  │    admin/  faculty/  student/  public/
  │    academics/ (offerings, enrollments, attendance, assessments, grading)
  │    fees/  feedback/  opportunities/  admission/
  │    resume/  career/  learning/  interview/  game/
  ├─ copilot/     shared endpoint; context builder per role Scope (§10.5)
  ├─ ml/          train, registry, eval set, drift, explain, predict
  ├─ llm/         LLMRouter, providers, cache, schemas, prompts, fallbacks, healthcheck
  ├─ context/     Unified Context Layer (StudentContext)
  ├─ ops/         audit, reliability, health
  └─ SQLite (WAL) via SQLAlchemy 2 · seed generator · data/reference
Outbound (LLM only): Gemini → Groq → NVIDIA NIM → OpenRouter(:free) → Anthropic Haiku → Ollama(opt.)
```

---

## 6. RBAC and data isolation

### Roles and claims

The JWT carries `sub` (user id), `role` (admin, faculty or student) and `pid` (the faculty or student profile id). Tokens are short-lived and stored in an httpOnly cookie.

### Scope resolver (single source of truth)

```
Scope(user):
  admin   → all offerings, all students, all opportunities
  faculty → offerings  = SELECT offering_id FROM teaching_assignments WHERE faculty_id = pid
            students   = SELECT student_id FROM enrollments WHERE offering_id IN offerings
            postings   = SELECT id FROM opportunities WHERE posted_by_id = pid AND posted_by_role='faculty'
            applicants = applications WHERE opportunity_id IN postings
  student  → self only (student_id = pid); offerings = own enrollments; own applications
```

The shared Copilot endpoint resolves the same `Scope`, so its context can only contain what the caller could already open in their own portal.

### Enforcement layers

1. **Path guard:** `/api/admin/*`, `/api/faculty/*` and `/api/student/*` each require the matching role.
2. **Object guard:** every route with `offering_id`, `student_id`, `opportunity_id` or `application_id` calls `require_in_scope(...)`. Out-of-scope requests return **404, not 403**, so the existence of other courses isn't revealed. The UI shows "You don't teach this course".
3. **Query guard:** repository functions take a `Scope` and always add `WHERE offering_id IN scope.offerings`. No unscoped repository function is exported to faculty or student routers.
4. **Write guard:** marks, attendance and grade publishing also verify the target student is enrolled in that offering.

### Isolation test suite (shown in the demo)

`tests/test_isolation.py` creates two professors with disjoint offerings and asserts:
- The demo professor cannot list, read or write the other's offerings, students, marks, attendance, grades, feedback, postings or applicants.
- A student cannot read another student's data.
- Faculty routes reject student tokens, and the reverse.
- Admin can read everything.

The suite runs in CI and is shown live (green) in the demo.

### Demo Role Switcher

Visible only when `DEMO_MODE=true`. Three buttons sign in seeded demo users:
- Admin
- **Prof. Ananya Rao — Chemical Engineering (3 courses)**
- Student (a ChE 2024-batch student enrolled in two of her courses)

No passwords are typed on screen.

---

## 7. Data model (SQLite, SQLAlchemy 2)

### Identity and organisation

| Table | Key columns and constraints |
|---|---|
| `users` | id, email UNIQUE, password_hash, role CHECK(admin, faculty, student), is_demo, created_at |
| `departments` | id, code UNIQUE (CHE, CSE, EE, ME), name |
| `batches` | id, admission_year UNIQUE (2023–2026), label |
| `programs` | id, code (BTECH), name, duration_semesters |
| `students` | id, user_id → users UNIQUE, roll_no UNIQUE, department_id, batch_id, program_id, current_semester, interests_json, skills_json, career_goal, prep_level (1–5, default 3), profile_updated_at |
| `faculty` | id, user_id → users UNIQUE, department_id, designation |
| `admins` | id, user_id → users UNIQUE, title (e.g. "Placement Officer") |

### Courses and teaching

| Table | Key columns and constraints |
|---|---|
| `courses` | id, code UNIQUE (e.g. CHL231), title, department_id, credits, skills_json (feeds career matching) |
| `terms` | id, code UNIQUE (2026-ODD), start_date, end_date, is_current |
| `course_offerings` | id, course_id, term_id, section; UNIQUE(course_id, term_id, section) |
| `teaching_assignments` | id, offering_id, faculty_id, role CHECK(instructor, co_instructor); UNIQUE(offering_id, faculty_id) |
| `enrollments` | id, offering_id, student_id, status CHECK(enrolled, dropped, completed); UNIQUE(offering_id, student_id) |

### Attendance

| Table | Key columns and constraints |
|---|---|
| `attendance_sessions` | id, offering_id, session_date, slot, method CHECK(manual, csv, qr, face), created_by; UNIQUE(offering_id, session_date, slot) |
| `attendance_records` | id, session_id, student_id, status CHECK(present, absent, late, excused); UNIQUE(session_id, student_id) |
| `face_descriptors` (P1) | id, student_id, descriptor BLOB (128 × float32), created_at. Never images |

### Assessment and grading

| Table | Key columns and constraints |
|---|---|
| `assessments` | id, offering_id, name, type CHECK(quiz, assignment, lab, midsem, endsem, project), max_marks > 0, weight_pct, held_on |
| `assessment_scores` | id, assessment_id, student_id, score (0..max_marks, NULL means absent); UNIQUE(assessment_id, student_id) |
| `grading_curves` | id, offering_id, version, bands_json `[{top_pct, grade_label, grade_point}]`, abs_fail_pct, status CHECK(draft, published), created_by, published_at; UNIQUE(offering_id, version) |
| `final_grades` | id, offering_id, student_id, curve_id, total_pct, rank_in_class, grade_label, grade_point; UNIQUE(offering_id, student_id) |
| view `student_sgpa_cgpa` | Credit-weighted from published `final_grades` |

### Fees and waivers

| Table | Key columns and constraints |
|---|---|
| `fee_structures` | id, program_id, batch_id, semester, components_json, total_amount |
| `fee_invoices` | id, student_id, term_id, amount_due, amount_paid, due_date, status CHECK(paid, pending, overdue, waived, partially_waived); UNIQUE(student_id, term_id) |
| `fee_payments` | id, invoice_id, amount, channel CHECK(sim_upi, sim_card, sim_challan, offline_cash, offline_dd, offline_neft), source CHECK(student_simulated, admin_recorded), status CHECK(success, failed, pending_verification, verified), reference UNIQUE (e.g. `SIM-UPI-20261213-4F9K2Q`), idempotency_key UNIQUE, paid_on, recorded_by NULL, verified_by NULL, verified_at NULL. **Stores no card, UPI or bank details** |
| `fee_waivers` | id, student_id, term_id, type CHECK(merit, need_based, sports, sc_st_scholarship, other), requested_amount, reason, status CHECK(submitted, approved, rejected), reviewer_id, remarks (required on decision), decided_at |

### Feedback (anonymous)

| Table | Key columns and constraints |
|---|---|
| `feedback_submissions` | id, offering_id, student_id, submitted_on (date only); UNIQUE(offering_id, student_id). Proves one-per-student. **Not linked to content** |
| `course_feedback` | id, offering_id, ratings_json (clarity, pace, difficulty, support 1–5), comment, sentiment_label, sentiment_score, term_id. **No student_id, no timestamp finer than term** |
| `feedback_summaries` | id, offering_id, n_responses, summary_json (struggles, appreciations, suggestions), model, generated_at |

### Opportunities and applications

| Table | Key columns and constraints |
|---|---|
| `opportunities` | id, type CHECK(campus_research, campus_lab, campus_ta, corporate_internship, corporate_job), title, description, organisation (lab or company), posted_by_role CHECK(admin, faculty), posted_by_id, department_id NULL, eligible_departments_json, eligible_batches_json, min_cgpa, skills_required_json, stipend_or_ctc, credit_option, location, mode CHECK(onsite, remote, hybrid), deadline, status CHECK(draft, open, closed), verified (admin, for corporate), created_at |
| `applications` | id, opportunity_id, student_id, resume_id, cover_note, match_score, match_breakdown_json, status CHECK(applied, shortlisted, interview, accepted, rejected, withdrawn), created_at, updated_at; UNIQUE(opportunity_id, student_id) |
| `application_events` | id, application_id, from_status, to_status, actor_id, note, at. Status history for the tracker |

### AI features and ML

| Table | Key columns |
|---|---|
| `resumes` | id, student_id, file_meta, parsed_json, skills_json, ats_score, created_at |
| `jd_analyses` | id, resume_id, jd_hash, opportunity_id NULL, keyword_gap_json, suggestions_json |
| `career_reports` | Per-student career-engine output |
| `learning_paths` | id, student_id, horizon CHECK(long, short), goal, target_offering_id NULL, opportunity_id NULL, plan_json, created_at |
| `quiz_attempts` | Learning-path quiz results |
| `interviews` | id, student_id, opportunity_id NULL, role, mode, transcript_json, rubric_json, overall |
| `predictions` | id, student_id, offering_id, model_version, predicted_pct, band, factors_json, prep_level, created_at |
| `model_versions` | version, kind, metrics_json, data_hash, eval_set_hash, git_sha, is_champion |
| `drift_reports` | Per-model drift results |

### Admission

| Table | Key columns |
|---|---|
| `applicants` | id, name, exam CHECK(JEE, NEET), rank, category, gender_pool, home_state, preferences_json, created_by. Synthetic demo applicants |
| `admission_evaluations` | applicant_id, results_json, created_at |
| reference CSVs | `data/reference/josaa_closing_ranks.csv`, `mcc_closing_ranks.csv`, loaded into read-only tables at boot |

### Motivation, community and ops

| Table | Key columns |
|---|---|
| `activity_log` | user_id, kind, xp, occurred_on |
| `ratings` | user_id, rating, rank |
| `badges` | user_id, badge_id, earned_at |
| `forum_threads`, `forum_posts` | P2 |
| `llm_cache` | feature, prompt_hash, schema_version, response_json, created_at |
| `audit_log` | actor_id, role, action, target_type, target_id, at, details_json |

---

## 8. Relative grading engine (professor)

1. **Weighted total.** For each enrolled student: `total_pct = Σ (score / max) × weight / Σ weights of conducted assessments`. Absent counts as 0 unless the professor marks it excused.
2. **Absolute fail floor.** Any `total_pct < abs_fail_pct` (default 35%) gets F / 0, regardless of the curve.
3. **Percentile bands** on the remaining students, sorted descending by total. Each band is a percentage of the class. The default, fully editable:

   | Share of class | Grade | Points |
   |---|---|---|
   | Top 10% | A+ | 10 |
   | Next 15% | A | 9 |
   | Next 25% | B | 8 |
   | Next 25% | C | 7 |
   | Next 15% | D | 6 |
   | Rest | E | 5 |

4. **Tie rule.** Students with equal totals always get the same (higher) grade, so a boundary never splits a tie.
5. **Live preview.** The histogram of totals, band cut lines, the count per grade and the average grade point update instantly as sliders move. This runs as a pure TypeScript function shared with a Python twin; a unit test checks both give the same output.
6. **Publish.** Writes `final_grades`, sets the curve to `published`, logs to `audit_log` and notifies students. Re-publishing creates a new version. Export to CSV and a print-ready PDF.

---

## 9. Opportunities & Applications module

### Listing types

| View | Types | Posted by | Tags |
|---|---|---|---|
| On-Campus | campus_research, campus_lab, campus_ta | Faculty | Department, professor, lab, stipend or credit, required skills, deadline |
| Off-Campus | corporate_internship, corporate_job | Admin / Placement Cell (verified) | Company, role, CTC or stipend, location, mode, eligible departments and batches, min CGPA, deadline |

### AI Fit / Match % (deterministic, explainable)

```
skills_student = resume.skills_json ∪ skills from courses completed with grade ≥ C (weighted by grade_point)
skill_fit      = weighted overlap(skills_required, skills_student)           0–1
academic_fit   = clamp((CGPA − min_cgpa) / 2 + 0.5, 0, 1)                    0–1
eligibility    = dept ∈ eligible ∧ batch ∈ eligible ∧ CGPA ≥ min_cgpa        gate
match_pct      = eligibility ? round(100 × (0.75·skill_fit + 0.25·academic_fit)) : 0
```

`match_breakdown_json` stores matched skills, missing skills and the eligibility reason. An ineligible listing is shown greyed out with the reason, never hidden. The LLM only writes a one-line "why you fit / what to add" note.

### Student flow
- Browse with filters (type, department, skill, deadline).
- **1-click Apply** uses the latest stored resume plus an optional cover note of up to 500 characters.
- **My Applications** shows a status timeline built from `application_events`.
- **"Prepare for this role"** opens `/student/interview?opportunityId=` or `/student/learning?horizon=short&opportunityId=` with the JD preloaded into the context.

### Professor flow
- Create and close research, lab or TA postings.
- The applicant list covers only their own postings: name, department, batch, CGPA, match %, resume preview.
- Status actions: Shortlist, Interview, Accept, Reject, each with an optional note.

### Admin / Placement flow
- Post and verify corporate listings, with eligibility filters.
- Pipeline metrics by department, batch, company and stage; conversion funnel (P1).

### Integrity rules
- One application per student per opportunity.
- Applications are blocked after the deadline.
- Every status change writes an `application_events` row.
- Students cannot change their own status, except to `withdrawn`.

**Seed rule:** all companies are fictional and labelled "Demo company", for example "Saptarishi Analytics (demo)" or "Narmada Process Systems (demo)". No real company names, logos or claimed listings appear anywhere in the app.

---

## 10. AI and ML features

### 10.1 Performance prediction (course-wise)

- **Features per student × offering:** attendance % to date, weighted assessment % to date, number of assessments conducted, prior CGPA, grade in the related prior course, self-rated preparation (`students.prep_level`, editable in Profile, 1–5), learning-path quiz average.
- **Training data:**
  - **Primary:** the synthetic institutional history produced by the seed generator for 2023–2025 batches. Its generative process is documented, so labels are honest about being synthetic.
  - **External benchmark:** UCI Student Performance (Cortez & Silva, 2008) and UCI Dropout & Academic Success (Realinho et al., 2022), both CC BY 4.0. These show the method works on real data.
- **Two models:**
  - **Early-warning:** uses only the first 30% of assessments plus attendance.
  - **Full:** uses all assessments to date.
- **Selection and governance:**
  - **Candidates:** Ridge, Decision Tree, Random Forest and HistGradientBoosting, each inside a pipeline.
  - **Validation:** 5-fold CV on the development split, and a **frozen evaluation set** that is never used for selection.
  - **Promotion:** champion/challenger on the same frozen set; rollback supported.
  - **Drift:** PSI per feature (flag > 0.2) plus mean shift (flag > 15%).
  - **Explanations:** SHAP TreeExplainer, with a fallback to importance × deviation; shown as the top 3 factors in plain language.
- **Bands:** At risk (< 40%), Watch (40–55%), On track.

### 10.2 Admission assistant (admin, and public P1)

- **Per JoSAA row:** `p = σ((closing_rank_est − rank) / scale)`. `closing_rank_est` is the 2026 closing rank adjusted by the 2024→2026 trend; `scale` comes from the spread across the three years. Bands: Safe ≥ 0.75, Target 0.35–0.75, Reach < 0.35.
- **Admin batch analytics:** load a synthetic applicant pool, then show for the institute's own branches the expected fill, the projected cut-off band and the applicant mix by category.
- **NEET:** the same engine on MCC data, using the latest available round per group, with the limitations from `SOURCES.md` shown in the UI.
- Shown as guidance, never as a guarantee.

### 10.3 Resume / ATS, careers, learning paths, interview

- **Resume / ATS:** deterministic ATS checks (sections, keyword coverage against the JD, quantified bullets, length, action verbs) plus LLM rewrite suggestions.
- **Careers:** cosine similarity between the student's skill vector (resume, course skills, interests) and the 18 profiles in `roles.json`, giving top-3 careers with confidence and a gap matrix.
- **Learning paths:**
  - Long-term roadmap (weeks, milestones, resources from `resources.json`).
  - Short-term sprint (days until an exam, weak topics from the marks grid, practice quiz).
  - Both schema-validated.
- **Interview:** resume-, role- and JD-aware; 5 questions with follow-ups. Rubric: score, communication, technicalAccuracy, problemSolving, strengths, improvements, nextSteps. Falls back to `question_bank.json`.

### 10.4 Feedback sentiment (P1)

Sentiment is scored locally with VADER for the label and distribution. The LLM then summarises recurring struggles, appreciations and 3 concrete teaching suggestions. Nothing is shown below 5 responses. Comments are paraphrased in the summary, never attributed to anyone.

### 10.5 Copilot (P1): shared, role-scoped

There is one endpoint, `POST /api/copilot/chat`, with body `{message, page: {route, entity_type?, entity_id?}}`. The server resolves `Scope(user)` and builds a role context:
- **Student:** `StudentContext` (§10.6).
- **Faculty:** an aggregate summary of their own offerings (attendance and marks distributions, at-risk counts, feedback summary once k ≥ 5, their own postings and applicant counts). Individual student details appear only for students enrolled in their offerings.
- **Admin:** institute aggregates (department × batch KPIs, fee collection, placement funnel, model status).

Any page entity is checked with `require_in_scope` before it is added to the context. The reply is `{reply, action?}`, and the action comes from a per-role whitelist:
- Student: `navigate`, `analyze_resume`, `explain_risk`, `start_interview`, `generate_path`, `open_opportunity`, `pay_fee`.
- Faculty: `navigate`, `open_course`, `open_grading`, `summarise_feedback`.
- Admin: `navigate`, `filter_students`, `open_waivers`, `open_mlops`.

Rate limit: 20 requests per minute per user.

### 10.6 Unified Context Layer

`StudentContext` holds:
- profile and department/batch
- enrolled offerings with attendance %, marks % and predicted band
- CGPA, skills, career goal, latest ATS score
- open applications with status
- recent interview scores, streak and rating
- current page

It rebuilds on these events: marks saved, attendance marked, grade published, resume analysed, application status changed, **profile updated**, fee paid.

---

## 10a. Fee payment loop (simulated, P0)

**Student: `POST /api/student/fees/pay`.** Body: `{invoice_id, channel: sim_upi | sim_card | sim_challan, outcome: success | failure, idempotency_key}`.

Rules:
1. The invoice must belong to the caller and be `pending`, `overdue` or `partially_waived`.
2. The amount defaults to the outstanding balance.
3. Creates a `fee_payments` row with a generated reference `SIM-<CHANNEL>-<YYYYMMDD>-<6 chars>`.
4. On success, it updates `amount_paid`. The invoice becomes `paid` when the balance reaches 0.
5. A repeated `idempotency_key` returns the original payment instead of charging twice.
6. Writes `audit_log` and an `activity_log` entry.

The "failure" outcome exists so the demo can show the error state and a retry.

**UI.** The method picker shows UPI, Card and Challan as labelled tiles. The panel itself is permanently labelled "Simulated payment — no money moves". **No card number, UPI ID, OTP or bank field exists anywhere**; one "Simulate payment" button produces the outcome.

**Receipt.** `GET /api/student/fees/receipts/{payment_id}.pdf` produces a receipt with the institute name, student, term, amount, channel, reference and timestamp, carrying the watermark "DEMO RECEIPT — SIMULATED PAYMENT".

**Admin: `POST /api/admin/fees/payments`.** Records an offline payment (cash, DD or NEFT) with a reference. It starts as `pending_verification`; `PATCH /api/admin/fees/payments/{id}/verify` moves it to `verified` and updates the invoice. Simulated student payments also appear in the admin view, tagged "simulated".

**Overdue logic.** A nightly job (on boot in the demo) marks invoices `overdue` when `due_date < today` and the balance is above 0.

---

## 11. LLMRouter — Reliable-LLM contract

Unchanged from v1.0.

**Interface:** `router.generate(feature, prompt, schema, cache, timeout_s)` returns `RouterResult` with data, provider, model, latency_ms, cache_hit, attempts and degraded.

**Chain:** Gemini → Groq → NVIDIA NIM → OpenRouter free → Anthropic Haiku (paid safety net) → Ollama (optional).

**Rules:**
- Keys rotate round-robin; a key cools down for 60 s after a `429` and is disabled for the session after a `401` or `403`.
- Fail over on `429`, `5xx`, timeout, empty output, or a schema failure after one repair retry. Switch in under 3 s.
- SQLite cache; demo paths are pre-warmed.
- Every feature has a static fallback, flagged as degraded.
- Logs record only provider, status and latency.
- Health check at T+0; admin-only chaos toggle.
- Resumes, JDs and feedback are passed as delimited data, never as instructions.

**Model IDs (verified 11 Dec 2026, re-verify at T+0):**
- Gemini: `gemini-3.6-flash`, then `gemini-3.5-flash-lite`
- Groq: `openai/gpt-oss-120b` (`llama-3.3-70b-versatile` is deprecated)
- Anthropic: `claude-haiku-5-5`
- NVIDIA and OpenRouter: chosen at T+0

---

## 12. Seed data (deterministic, `seed.py --seed 42`)

| Entity | Seed |
|---|---|
| Departments | Chemical Engineering (CHE), Computer Science & Engineering (CSE), Electrical (EE), Mechanical (ME) |
| Batches | 2023, 2024, 2025, 2026 |
| Students | **160** (10 per department × batch). Names are synthetic Indian names; roll numbers like `24CHE007` |
| Faculty | **8** (2 per department). Demo professor: **Prof. Ananya Rao (CHE)**, teaching **3 offerings**: CHL231 Chemical Reaction Engineering, CHL221 Heat Transfer, CHP203 Process Control Lab. A second CHE professor teaches 2 other CHE offerings, which is what the isolation demo uses |
| Admins | Registrar/Admin and Placement Officer |
| Courses | ~24 catalogue courses (6 per department) with credits and skills; current term `2026-ODD` offerings plus history for past terms |
| Enrollments | Each student in 4–5 current offerings; the demo student is in 2 of Ananya Rao's courses |
| Attendance | ~30 sessions per offering, with realistic absence patterns |
| Assessments | Quiz ×2, assignment, mid-sem, lab; end-sem pending, so grading is demoable |
| History | Past terms with published grades → CGPA, and training data for the predictor (documented generative process) |
| Fees | One invoice per student per term: ~70% paid, 20% pending, 10% overdue. Payment history mixing simulated student payments and admin-recorded offline payments (3 awaiting verification). 12 waiver applications in mixed states. **The demo student has one overdue invoice** to pay live |
| Feedback | ≥ 8 anonymous responses for each of the demo professor's offerings (mixed sentiment); 2 offerings deliberately under k = 5, to show the privacy gate |
| Opportunities | 6 on-campus (4 from Ananya Rao: catalysis research, CFD lab internship, a TA role, process-safety project) and 10 corporate (software, core chemical, analytics; internships and jobs; all fictional "(demo)" companies) |
| Applications | ~40 across states, with full `application_events` history: some to the demo professor's postings, and at least 12 to corporate listings, so the admin applicant view and funnel have data |
| Applicants | 300 synthetic JEE applicants for the admission analytics |
| Gamification | 60 days of activity for leaderboard and heatmaps |

---

## 13. API surface (FastAPI, `/api`)

| Prefix | Routes |
|---|---|
| `auth` | `POST /login`, `POST /logout`, `GET /me`, `POST /demo/{role}` (DEMO_MODE only) |
| `admin` | `/overview`, `/students` (filters), `/students/{id}`, `/faculty`, `/offerings`, `PUT /offerings/{id}/assignments`, `/fees/invoices`, `POST /fees/payments`, `PATCH /fees/payments/{id}/verify`, `/fees/waivers`, `PATCH /fees/waivers/{id}`, `/admissions/evaluate`, `/admissions/batch`, `/opportunities` (CRUD for corporate), `PATCH /opportunities/{id}/verify`, `GET /opportunities/{id}/applicants`, `PATCH /applications/{id}/status`, `/placements/funnel`, `/ml/versions`, `/ml/train`, `/ml/rollback/{v}`, `/ml/drift`, `/risk/flags`, `/audit` |
| `faculty` | `/offerings` (mine), `/offerings/{id}`, `/offerings/{id}/students`, `/offerings/{id}/attendance/sessions`, `POST …/attendance/sessions`, `PUT …/attendance/sessions/{sid}`, `POST …/attendance/import`, `/offerings/{id}/assessments` (CRUD), `GET/PUT /offerings/{id}/scores`, `GET/POST /offerings/{id}/grading/curves`, `POST …/grading/curves/{cid}/publish`, `GET …/grading/export.{csv,pdf}`, `/offerings/{id}/feedback`, `/offerings/{id}/feedback/summary`, `/postings` (CRUD, mine), `/postings/{id}/applicants`, `PATCH /applications/{id}/status` |
| `student` | `/home`, `GET/PATCH /profile`, `/offerings`, `/offerings/{id}`, `/grades`, `/prediction`, `POST /resume/analyze`, `POST /resume/build`, `/careers`, `POST /learning/path`, `POST /learning/quiz/{id}/submit`, `POST /interview/start`, `/answer`, `/finish`, `/opportunities?view=campus\|corporate`, `/opportunities/{id}` (+ match), `POST /opportunities/{id}/apply`, `/applications`, `PATCH /applications/{id}/withdraw`, `/fees`, `POST /fees/pay`, `GET /fees/receipts/{payment_id}.pdf`, `POST /fees/waivers`, `POST /feedback/{offering_id}`, `/game/me`, `/game/leaderboard` |
| `copilot` | `POST /chat` (all roles; scoped per §10.5) |
| `public` | `/admission/check` (P1) |
| `ops` | `/router/status`, `POST /router/chaos` (admin), `/health` |

Every route has an RBAC dependency, Pydantic request and response models, and rate limits on AI routes.

Status changes on applications use the same service (`opportunities.service.set_status`) for faculty and admin. It records an `application_events` row and checks ownership: faculty can change their own postings, admin can change corporate postings.

---

## 14. Frontend

- **Tailwind** mapped to Studio Sage tokens.
- **Radix primitives**, styled by us.
- **Data and state:** TanStack Query and Zustand.
- **Charts:** Recharts or visx.
- **Tables:** TanStack Table, with virtualised rows for the 160-row directory.
- **Marks grid:** a custom grid built on TanStack Table, with keyboard navigation and paste from Excel.
- **3D (P2):** `@react-three/fiber` and drei.

Layouts:
- Each role has its own sidebar (navigation from §4).
- The top bar shows the role badge, term selector (admin and faculty), theme toggle, and, for students, the streak and rank pills.

---

## 15. 3D campus and gamification (P1/P2)

- **3D Study Hall (P2, time-boxed 2 h):**
  - procedural hall, five pods (01–05), soft shadows, no remote assets
  - Socket.io presence at 10 Hz
  - HUD: People and Chat pills (top left), active-speaker pill (top centre), floating control dock (bottom), zone selector (bottom right)
  - "AR-ready" toggle only on WebXR devices
  - Forums: P2 after the hall
- **Gamification (P1):**
  - XP events: lesson, quiz, interview, attendance, resume, application.
  - Elo-style rating starting at 1200. Ranks: Newbie < 1200 · Pupil 1200–1399 · Specialist 1400–1599 · Expert 1600–1899 · Candidate Master 1900–2099 · Grandmaster ≥ 2100.
  - Streak counted on IST days; 365-day heatmap.
  - Leaderboard filterable by global, campus or department.

---

## 16. Zero-Leak Security Policy (mandatory)

Copied verbatim into the root `CLAUDE.md` at `START BUILDING`.

### 16.1 Secret isolation
- **No hardcoding.** Keys, secrets, passwords, tokens and DB URLs never appear in code, config, scripts, docs or fixtures.
- **Environment files only.** `backend/.env` and `frontend/.env.local`; `.env.example` contains placeholders only.
- **Nothing in the browser.** Never use `NEXT_PUBLIC_` for private keys. All LLM and third-party calls go through FastAPI; Next.js holds only `BACKEND_URL` and `SESSION_SECRET`.

### 16.2 `.gitignore` and pre-commit
- **`.gitignore`** covers at least:
  - `.env`, `.env.*`, `!.env.example`
  - `*.pem`, `*.key`, `*.p12`, `*credentials*.json`, `*serviceAccount*.json`, `google-services.json`, `secrets/`
  - `.venv/`, `node_modules/`
  - `*.sqlite`, `*.sqlite-journal`, `*.db`, `backend/models/registry/*.pkl`
  - **`.planning/`** (internal notes and the denylist), `examples but have to improve/`, `data downloaded by claude/` (raw local material), `*.mp4`, `*.mov`
- **Pre-commit scanner.** `scripts/check-secrets.sh` blocks a commit on anchored patterns: `sk-ant-…`, `sk-[A-Za-z0-9]{20,}`, `AIza[0-9A-Za-z_-]{35}`, `gsk_…`, `nvapi-…`, `ghp_…`, `github_pat_…`, `-----BEGIN … PRIVATE KEY-----`, and `(password|secret|api_key)\s*[:=]\s*'…'`.
- **No blind staging.** Never `git add .`; always review `git status` and `git diff --cached`.
- **GitHub.** Turn on secret scanning and push protection.

### 16.3 Logging, errors and redaction
- Never log the environment, headers or keys. Router logs record provider, status code and latency only.
- Errors returned to the client are generic.
- Any Next.js module that reads a secret starts with `import "server-only"`.

### 16.4 Packaging
- `scripts/package-zip.sh` builds the ZIP with **`git archive HEAD`**, so only tracked files can be included. Anything git-ignored (`.planning/`, `.env*`, raw folders, databases, `.pkl`, `node_modules/`, `.venv/`) is excluded by construction. The script then unzips to a temporary folder and runs both scanners on it, failing the build on any hit.
- Screenshots never show `.env` files, key fields or credentials; the demo switcher avoids typed passwords.
- The final secret scan runs over the unzipped package and the exported DOCX/PDF text.

### 16.5 Data hygiene
- All people, applicants and companies are synthetic.
- Face descriptors are created live and never committed.
- Demo passwords come from `DEMO_PASSWORD` at seed time.
- Feedback has no link back to the student who wrote it.

### 16.6 Incidents
If a key leaks: revoke and rotate it at the provider first, then clean the history.

### 16.7 Commits
Commits contain no Claude co-author or attribution lines.

### 16.8 Repo cleanliness (public and judge-facing artifacts)

**Rule.** Every public or judge-facing artifact names only this project, its own team, its open-source libraries and its public datasets. These artifacts are: the repo (all tracked files, including code, comments, UI text, `README.md`, `BLUEPRINT.md`, `DESIGN_SYSTEM.md`, `CLAUDE.md` and `THIRD_PARTY.md`), commit messages, `docs/` (Markdown, DOCX, PDF), screenshots, the ZIP, the deck and the demo video. They contain no names of other projects, other teams' repos, other hackathons, or inspiration links.

**Where internal material lives.** `.planning/` in the repo root, git-ignored:
- `.planning/INTERNAL_NOTES.md`: research notes and the pattern ledger.
- `.planning/denylist.txt`: one term or regex per line.

**`scripts/check-clean-repo.sh`** runs as a pre-commit hook, in `package-zip.sh` and in `export-docs.py`:
1. Builds the file set from `git ls-files` plus the staged diff, `docs/**` (including text extracted from `.docx` and `.pdf`), and the latest commit message.
2. Matches each file against a **generic hackathon-listing-site URL pattern kept in the script**. The pattern is assembled from fragments at runtime, so the script never contains the literal domain and never flags itself.
3. Also matches against **`.planning/denylist.txt`** (case-insensitive, word-bounded). The denylist stays git-ignored, so the tracked script never contains the names it guards against.
4. On any hit, prints the file and line and exits non-zero, which blocks the commit, ZIP or docs export.
5. If the denylist is missing (for example in CI), it runs the generic checks and prints a warning rather than passing silently.

**Pitch rule.** The deck and video talk only about this product's own measured results.


---

## 17. Originality policy

1. **Our own code and prompts.** All application code, prompts and UI copy are written by us during the hackathon window. No third-party application code or prompt text is copied, so nothing beyond the libraries and datasets needs attribution.
2. **`THIRD_PARTY.md`** lists only open-source libraries (npm and pip, with licences) and public datasets (UCI, JoSAA, MCC, O*NET reference) and their terms.
3. **Pre-collected data.** The public reference data in `data/reference/` was collected before T0 with organiser approval, and every source is listed in `SOURCES.md`.
4. **AI assistance.** Using AI coding assistance is disclosed honestly in the documentation's methodology section if SVC asks. Commits carry no co-author lines (owner's preference).
5. **No fake claims.** Every number in the docs or the pitch comes from the repo: registry metrics, test results, Lighthouse runs. Synthetic data is labelled as synthetic.

---

## 18. `.env.example` (placeholders only)

```
# ---------- backend/.env ----------
APP_ENV=development
DEMO_MODE=true
DEMO_PASSWORD=change_me_locally
JWT_SECRET=generate_a_long_random_string
DATABASE_URL=sqlite:///./data/campus.sqlite
CORS_ORIGINS=http://localhost:3000
FEEDBACK_MIN_K=5

LLM_CHAIN=gemini,groq,nvidia,openrouter,anthropic,ollama
LLM_TIMEOUT_S=12
LLM_COOLDOWN_S=60
GEMINI_API_KEYS=your_key_1,your_key_2
GEMINI_MODELS=gemini-3.6-flash,gemini-3.5-flash-lite
GROQ_API_KEYS=your_key_1
GROQ_MODELS=openai/gpt-oss-120b
NVIDIA_API_KEYS=your_key_1
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_MODELS=choose_at_T0
OPENROUTER_API_KEYS=your_key_1
OPENROUTER_MODELS=choose_free_model_at_T0:free
ANTHROPIC_API_KEYS=your_key_1
ANTHROPIC_MODELS=claude-haiku-5-5
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODELS=
YOUTUBE_API_KEY=optional_P1

# ---------- frontend/.env.local ----------
BACKEND_URL=http://localhost:8000
SESSION_SECRET=generate_a_long_random_string
```

---

## 19. Repository layout

```
campus-os/
├─ CLAUDE.md  BLUEPRINT.md  DESIGN_SYSTEM.md  README.md  THIRD_PARTY.md  .gitignore  .env.example
├─ .planning/             (git-ignored, local only) INTERNAL_NOTES.md · denylist.txt
├─ data/reference/        josaa_closing_ranks.csv · mcc_closing_ranks.csv · roles.json · resources.json · question_bank.json · SOURCES.md
├─ scripts/               check-secrets.sh · check-clean-repo.sh · package-zip.sh (git archive) · screenshots.ts · export-docs.py · reset-demo.sh
├─ backend/
│  ├─ app/
│  │  ├─ main.py config.py deps.py security.py
│  │  ├─ authz/ (scope.py, guards.py)
│  │  ├─ db/ (models/, session.py, seed/)
│  │  ├─ domains/ (admin/ faculty/ student/ public/ academics/ fees/ feedback/ opportunities/ admission/ resume/ career/ learning/ interview/ copilot/ game/)
│  │  ├─ grading/ (engine.py)            # twin of frontend lib/grading.ts
│  │  ├─ matching/ (match.py)
│  │  ├─ ml/ (train.py registry.py eval_set.py drift.py explain.py predict.py)
│  │  ├─ llm/ (router.py providers/ cache.py schemas/ prompts/ fallbacks/ healthcheck.py)
│  │  ├─ context/ (student_context.py)
│  │  └─ ops/ (audit.py reliability.py)
│  ├─ models/registry/
│  └─ tests/ (test_isolation.py test_grading.py test_match.py test_router.py test_feedback_k.py test_fees.py test_copilot_scope.py …)
├─ frontend/
│  ├─ app/ ((public)/ login/ admin/ faculty/ student/ api/)
│  ├─ components/ (ui/ charts/ grid/ copilot/ game/ campus3d/)
│  ├─ lib/ (api.ts grading.ts server-only.ts theme.ts)
│  └─ styles/tokens.css
└─ docs/ (SVC_BUILDATHON_DOCUMENTATION.md → .docx/.pdf, screenshots/{light,dark}, challenges.log)
```

---

## 20. Timeline (T0 = official start on 13 Dec)

**Honest scope note:** v1.2 moves fees (with simulated payment) and course feedback into P0 and adds the profile editor and admin applicant management. **P0 now fills about 16.5 of the 20 hours.** That leaves roughly 3 hours for P1 (Copilot, gamification, then one stretch item). **P2 (3D hall, forums) is not expected.** The plan protects P0, the isolation suite and the freeze.

### 20 h sprint

| Hours | Block | Done when |
|---|---|---|
| 0–1 | Repo init in the project folder, `.gitignore` (incl. `.planning/` and raw folders), **both scanners as pre-commit hooks**, `CLAUDE.md`, `.env.example`, scaffolds, tokens, reference data wired in | First commit passes `check-secrets` and `check-clean-repo` |
| 1–3 | Full schema, deterministic seed, auth, demo switcher, **scope resolver and guards, isolation tests** | `test_isolation.py` green |
| 3–4 | LLMRouter, cache, health check, fallbacks | Health table green on ≥ 3 providers |
| 4–5.5 | ML: synthetic history, UCI benchmark, eval set, registry, drift, explain | Both models registered |
| 5.5–8 | **Faculty portal:** My Courses, attendance (manual, CSV, QR), assessments and marks grid, **grading curve with histogram and publish** | Prof publishes a curve → student sees the grade |
| 8–9.5 | **Student portal shell:** home, academics, grades, prediction card, **profile editor** | Editing prep level or skills changes the prediction and matches |
| 9.5–11 | Resume analyzer and ATS | Upload → score → suggestions |
| 11–12 | Careers and learning paths (long and short) | Both horizons generate |
| 12–13 | Interview (text) | 5 questions plus rubric |
| 13–14.5 | **Opportunities:** listings, match %, apply, My Applications; **shared applicant component** used by the professor (own postings) and the admin (corporate) | Apply → admin shortlists → student timeline updates |
| 14.5–15.5 | **Fees:** student invoices, **simulated pay plus receipt**, waivers; admin offline payment record/verify, waiver queue | Overdue → simulated pay → receipt → admin sees it |
| 15.5–16.5 | **Course feedback:** submit, k ≥ 5 gate, VADER distribution, LLM summary. **Admin:** overview, directory, admission assistant (JoSAA), MLOps, reliability with chaos | Every demo-script step runs |
| **16.5** | **GATE: all P0 green, isolation and fee tests green, both scanners clean?** If not, fix only | — |
| 16.5–18 | Shared Copilot endpoint (all roles) and gamification | Copilot answers in all 3 portals within scope |
| 18–19.5 | **One** of: placement funnel (cheapest, data already exists), voice interview, or webcam attendance | Time-boxed |
| 19.5–20 | Pre-warm cache, `reset-demo.sh`, tag `v1.0-freeze` | **CODE FREEZE** |

### After the freeze

| Hours | Block |
|---|---|
| 20–26 | Sleep |
| 26–30 | QA: demo path 3×, isolation suite, kill-switch per provider, light/dark pass |
| 30–33 | Deploy, keep-warm ping, seed-on-boot. Local demo stays primary |
| 33–37 | Docs (DOCX and PDF ≤ 10 MB), Playwright screenshots per portal in light and dark, **secret and cleanliness scans** on the docs and the ZIP |
| 37–41 | Deck and 3–4 min video (cleanliness rule §16.8 applies) |
| 41–44 | Rehearsal ×3 and Q&A prep |
| 44–46 | **Submit** |
| 46–48 | Buffer |

---

## 21. Demo script (about 4 min; every step is P0)

1. **0:00 — Landing.** Three portals, one platform. Sign in as **Prof. Ananya Rao** with the switcher.
2. **0:15 — Isolation.** She sees only her 3 courses. Paste another course's URL → "You don't teach this course". Cut to the isolation tests passing.
3. **0:35 — Grading.** In Heat Transfer, paste end-sem marks, open Grading, drag the "Top 10%" band and watch the histogram, then Publish.
4. **1:00 — Feedback.** 9 anonymous responses with sentiment, an AI summary and 3 teaching suggestions. Another course shows "Needs 5 responses".
5. **1:15 — Student.** Switch to the student: new grade and CGPA, a risk card with factors. **In Profile, add "CFD, Python" and raise prep level**; the prediction and matches update live.
6. **1:50 — Opportunities.** "CFD lab internship (Prof. Rao)" now shows 82% match. 1-click Apply. "Prepare for this role" opens the interview with the JD; answer one question for rubric feedback.
7. **2:30 — Fees.** Pay the overdue invoice with simulated UPI → reference and demo receipt.
8. **2:45 — Admin.** The payment appears as simulated; approve a waiver with remarks; shortlist a corporate applicant (the student's tracker updates); admission assistant on a JEE rank (Safe/Target/Reach); MLOps champion/challenger and drift.
9. **3:30 — Reliability.** Turn Gemini off and repeat a request: it's served by Groq.
10. **3:50 — Close.** Outcomes, privacy and governance, what's next.

---

## 22. Documentation plan (12 SVC sections)

Generated from repo facts at T+33, then exported to DOCX and PDF of at most 10 MB.

| # | Section | Source |
|---|---|---|
| 01 | Overview | README; three-portal summary |
| 02 | Problem | PS01 plus the institutional framing |
| 03 | Solution | §3 portals and §9 Opportunities |
| 04 | Architecture | §5 diagram and §6 RBAC/isolation diagram |
| 05 | Tech | Lockfiles |
| 06 | Methodology | §20 timeline, isolation tests, security and originality policies |
| 07 | AI/ML | Registry JSON, grading engine, match formula, router config |
| 08 | Datasets | `data/reference/SOURCES.md`, UCI citations, synthetic-data statement |
| 09 | APIs | LLM chain, Web Speech, face-api, YouTube (if used) |
| 10 | Screenshots | Per portal, light and dark |
| 11 | Challenges | `docs/challenges.log` |
| 12 | Future | Cut items plus roadmap |

---

## 23. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Scope too large for one person in 20 h | Strict tiers, gate at 15.5 h, P2 expected to slip, demo script built around P0 |
| Isolation bug found by a judge | Scoping in the data layer, 404-on-out-of-scope, isolation suite in CI and in the demo |
| Grading disputes (ties, absentees) | Documented tie rule, excused flag, versioned publish with audit |
| Feedback de-anonymisation | Content table has no student link; k ≥ 5 gate; dates coarsened to term |
| Fake listings read as real | All companies fictional with a "(demo)" label |
| Free-tier LLM limits | Router chain, cache pre-warm, paid Haiku net, static fallbacks |
| Model ID retired | IDs in `.env`; health check at T+0 |
| Synthetic-data criticism | Clear labels, documented generator, UCI benchmark for external validity |
| Free-host cold start | Local demo is primary; keep-warm; seed-on-boot |
| Secret leak | §16 policy, scanner, push protection, final package scan |
| Internal notes or other projects' names leak into public artifacts | `.planning/` git-ignored, `git archive` ZIP, `check-clean-repo.sh` on commit, ZIP and docs export |
| Simulated payment mistaken for a real one | Permanent "Simulated" label, watermarked receipt, no payment-detail fields, `SIM-` references |
| Copilot leaks out-of-scope data | Shared endpoint resolves `Scope` and checks page entities; `test_copilot_scope.py` |

---

## 24. Open items

1. ~~Pre-T0 reference data~~ **Done 11 Dec (approved):** `data/reference/` has JoSAA 2024–26, MCC 2024–25, roles, resources, question bank and `SOURCES.md`.
2. API keys into the local `.env` (never in chat); health check at T+0.
3. Official start time on 13 Dec and the deadline timezone.
4. Final project name.
5. **Owner decision at the gate (T+16.5):** the single stretch item (placement funnel recommended, since its data comes free from P0).
6. **Repo root:** initialise git in `E:\SVC AI hackathon` itself, so the existing docs and `data/reference/` stay where they are. `.gitignore` covers `.planning/` and the raw folders, and `git archive` keeps them out of the ZIP.
7. **Rank names (optional):** the six rank titles in §15 are the exact names a well-known competitive-programming site uses. They aren't a hackathon reference, but renaming them (for example Novice → Apprentice → Practitioner → Expert → Master → Grandmaster) avoids looking borrowed. Owner's call.
