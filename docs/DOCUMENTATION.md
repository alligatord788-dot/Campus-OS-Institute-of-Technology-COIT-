# CampusOS Institute of Technology (COIT) — Project documentation

**Live demo:** https://campus-os-institute-of-technology-c.vercel.app

SVC Buildathon 2026 · Problem Statement 01: AI-Powered Education & Career Intelligence Platform

Sign in to any portal (Student, Professor or Admin) with any email and password to open the sample account for that role. All people and records are synthetic. On free hosting the server sleeps when idle; the first visit after a quiet spell shows a starting screen for about a minute.

**Source code:** https://github.com/alligatord788-dot/Campus-OS-Institute-of-Technology-COIT-

---

## 01 · Overview

CampusOS Institute of Technology (COIT) is one platform with three strictly separated portals:
- **Student:** a personal academic and career hub.
- **Professor:** a course-scoped teaching workspace.
- **Admin / placement cell:** institute operations and intelligence.

A public institute site carries rankings, news and the academic calendar, and lets JEE (Advanced) aspirants check their chances for the institute's four B.Tech programmes. AI is used where it helps a decision, and every AI answer has a rule-based backup, so the product never goes dark.

**At a glance:**
- 3 portals and a public institute site.
- 45 screens.
- 42 automated tests, covering isolation, grading, fees, matching, the LLM router, course pages, the study chat, the campus score and end-to-end flows.
- Official JoSAA (2024–2026) closing-rank data.
- A course-outcome forecaster with champion/challenger MLOps.
- Works fully offline from AI providers.

## 02 · Problem

Students, professors and administrators work from disconnected tools, and each group is missing something different:

- **Students** learn they are failing a course only when grades are published. Career advice is generic and ignores their transcript. Opportunities arrive as unfiltered notices.
- **Professors** spend hours on attendance, mark sheets and relative grading in spreadsheets. They rarely get structured, anonymous feedback they can act on mid-term.
- **Administrators** chase fee status and waiver requests by hand. They have no early view of academic risk across departments, and they evaluate applicants against closing ranks from PDFs.

AI tools exist, but they are single-purpose, unaware of institutional data, and often unsafe with it: one user can see another's records, and features fail when a model API is down.

### What existing campus platforms already cover

Many of the operational gaps above are already addressed by campus platforms sold in India (CampusOS at campusos.in, in the first row, is an unrelated company; COIT is not affiliated with it):

| Platform | What it already covers |
|---|---|
| **CampusOS** (campusos.in) | One system from admissions to alumni: attendance, timetable, exams and grading, an LMS, fees with a payment gateway, a placement CRM with student readiness scoring, a resume builder and mock tests, at-risk alerts on attendance and grade thresholds, feedback, sports and activities, a parent portal, NAAC/NEP reports and audit trails |
| **Campx** (campx.in) | Academics, finance, operations, an enrolment CRM and HR on one data layer, with Medha, a permission-aware AI assistant for students, faculty and administrators (chat, voice, one-click analysis of results tables, workflow agents) |
| **Camu** | A unified student information system and LMS, with an AI content studio that turns a professor's reference material into courses, quizzes, flashcards and study aids; online exams with proctoring; outcome-based education |
| **Creatrix Campus** | A student-success module that ranks risk with its reasons attached, gives each alert an owner and a due date, and tracks advising and interventions |
| **MasterSoft** | A college ERP with 25+ modules, biometrics, BI dashboards and outcome-based education |

Standalone tools also exist outside these platforms: JEE (Advanced) college predictors built on past JoSAA closing ranks (for example Collegedunia, Cracku and MathonGo), and AI mock-interview services sold to colleges (for example PrepFree and MockLingo).

So one student record, attendance, fees, placement tracking, threshold alerts, a permission-aware AI assistant and AI-generated course content are no longer new on their own. COIT has them too, but they are not where it is different.

### The gaps that remain

- **Aspirants** check their chances on third-party predictor sites that cover every IIT from outside. The institute itself has no view of how this cycle's applicants compare with its own closing ranks.
- **Students' achievements outside the classroom** (hackathons, sports, cultural events, leadership) sit in separate activity registers. Nothing turns them, together with academics, into a fair, transparent standing on campus.
- **Studying** happens in general-purpose chatbots that know nothing about the course's own notes, and nothing tells the student when an answer is not from the syllabus.
- **Exam and interview preparation** lives in separate tools that do not see the student's marks, weak topics or resume.
- **Risk predictions** go to advisors; the student rarely sees their own forecast or what would change it.

### What COIT adds

These are the features we did not find described on the platforms above:

1. **Admission chances on the institute's own site.** An aspirant enters a JEE (Advanced) category rank, category and seat pool and sees, for each of the institute's B.Tech programmes, the expected closing rank, a probability, a Safe / Target / Reach label and the seats, from three years of the institute's own JoSAA closing ranks and their trend. The same model shows the admin how this cycle's applicant pool sits against those cutoffs. Predictor sites work from outside the institute; the admissions modules of campus platforms manage enquiries and applications but do not estimate a candidate's chances.
2. **A campus-wide competitive score.** One score out of 1000 combines academics (CGPA, attendance and study activity) with verified technical, sports, cultural and leadership achievements. The rules are published on the page: points by level (institute to international) and result (participation to gold), area weights, and ranks from Novice to Grandmaster. Students claim an achievement with proof; an admin verifies it. Overall and activity rankings are institute-wide, and the department filter applies to academics only. Existing platforms record activities and score placement readiness, but we found no published, rules-based all-round ranking.
3. **Study chat that answers from the course's own notes.** For each course, the chat searches the material that course's professor uploaded and cites the exact passages as [M1], [M2], which open the note. When the topic is not in the notes, it says so before answering, and web search is used only when the student allows it, with sources shown. Without AI keys it still quotes the closest passage. Existing assistants answer questions over institutional records or help professors generate content; we found none that grounds and cites student answers in one course's own notes.
4. **Exam preparation from the student's own results.** Every assessment opens a question-wise review: marks per question against the class average, the topic, a model answer and the common mistake. Learning plans start from a weak course, a target opportunity or a custom goal (topics, duration, focus) and include quizzes that count towards the study streak.
5. **Interview practice inside the platform, from the student's own resume.** The mock interview takes questions for the target role and from the student's uploaded resume, asks follow-ups, scores the answers with a rubric and accepts spoken answers. Standalone interview services exist; here the practice uses the resume, skills and target role the platform already holds, with no separate account.
6. **Forecasts the student can see and act on.** Each student sees a predicted score for every current course and which factors (attendance, early marks, internal marks, preparation, prior CGPA) move it, compared with the class average. The model is governed: a frozen evaluation set, champion/challenger promotion, rollback and drift checks.
7. **AI that keeps working when a provider fails.** Every AI answer is checked against a schema, falls over across six providers, and ends in a cached or rule-based answer if all of them fail. The admin can switch a provider off live to watch the next one answer.

For professors, relative grading in the IIT style (percentile bands with a live histogram, an absolute fail floor and a rule that equal totals always get the same grade) is built in, where the platforms above describe grading only in general terms.

This comparison uses public product pages only; vendors may offer more than they publish.

Sources:
- CampusOS: https://campusos.in
- Campx and Medha: https://campx.in and https://campx.in/platform/medha
- Camu LMS: https://camudigitalcampus.com/learning-management-system/
- Creatrix Campus, student success: https://www.creatrixcampus.com/solutions/student-success
- MasterSoft college ERP: https://iitms.co.in/college-erp
- JEE (Advanced) college predictors: https://collegedunia.com/jee-advanced-college-predictor, https://cracku.in/jee-advanced-college-predictor/, https://tools.mathongo.com/jee-advanced-college-predictor
- AI mock-interview services for colleges: https://www.prepfree.in/, https://mocklingo.com/business-solutions/colleges

## 03 · Solution

| Portal | What it gives |
|---|---|
| **Student** | Course-wise forecasts with reasons · profile-driven careers and skill gaps · resume ATS and builder · short and long learning paths with quizzes · mock interviews with a rubric · opportunities ranked by match % with apply and tracking · simulated fee payment, receipt and waivers · anonymous feedback · streaks, rating and leaderboards |
| **Professor** | Roll call, CSV and live-code attendance · assessment editor · marks grid with paste-from-Excel validation · relative grading with a live histogram, publish/unpublish and CSV/PDF export · feedback released at k ≥ 5 with sentiment and an AI summary · research/lab/TA openings and applicants |
| **Admin** | KPIs and risk by department · directories · course assignment · invoices, offline payments with verification, the waiver queue · admissions: this cycle's applicants and a candidate check against the institute's own closing ranks · corporate drives and applicant status · placement funnel · MLOps · AI reliability with a chaos switch · audit log |
| **Shared** | A Copilot on every page, built only from data the user may see, that can propose a safe page action |

**The core loop.** A professor publishes grades, and the student's CGPA, skills and forecasts update. The student's profile edit changes opportunity match % live. An application status set by the professor or placement cell appears on the student's tracker. A payment or waiver decision updates the invoice for both sides.

## 04 · Architecture

```
Browser ─► Next.js 16 (App Router)   proxy.ts: role-tree redirects (UX only)
             │  /api/* rewritten server-side (first-party cookie; no keys in the browser)
             ▼
          FastAPI ─► authz/scope.py (Principal → Scope: offerings, students, postings)
             │        ├─ services: grading · matching · fees · feedback · admission · resume · career · learning · interview · copilot · gamification
             │        ├─ ml/pipeline.py: CV model selection · frozen eval set · registry · drift · UCI benchmark
             │        └─ llm/router.py: Gemini → Groq → NVIDIA → OpenRouter → Anthropic → Ollama → rule-based fallback
             ▼
          SQLite (WAL) · seed: deterministic synthetic institute (seed 42)
```

**Role-based access and isolation:**

| Role | Can read and write |
|---|---|
| Student | Only their own records, and their own enrolled offerings |
| Professor | Offerings in `teaching_assignments` for them, students enrolled in those offerings, and their own postings with those postings' applicants |
| Admin | Everything. Campus postings stay read-only for status changes; only the posting professor may move applicants |

- Out-of-scope objects return **404** (existence is not revealed), wrong role **403**, anonymous **401**.
- Every write is audited.
- `tests/test_isolation.py` checks each rule, including that the Copilot context holds no other student's name.

## 05 · Technology

| Layer | Choice | Why |
|---|---|---|
| Frontend | Next.js 16.5, React 19.3, TypeScript 5.9, Recharts, lucide-react, self-hosted Manrope and Newsreader | App Router, server rewrites for a same-origin API, small dependency set |
| Styling | Plain CSS with design tokens (light and dark), WCAG AA colour pairs | No UI kit look, about 19 KB of CSS |
| Backend | FastAPI 0.168, SQLAlchemy 2.1, Pydantic 2.14, SQLite (WAL) | Typed contracts and zero-ops storage |
| Auth | argon2 password hashing, HS256 JWT in an httpOnly SameSite cookie | No tokens in JavaScript |
| ML | scikit-learn 1.10 (ridge, decision tree, random forest, histogram gradient boosting), pandas, NumPy | Fast on CPU, explainable |
| NLP | VADER (local sentiment), pypdf and python-docx (resume parsing), ReportLab (receipts and grade sheets) | Runs locally |
| AI providers | Gemini, Groq, NVIDIA NIM, OpenRouter, Anthropic, Ollama (all optional) | Free tiers first, paid safety net, local option |

Exact versions are pinned in `backend/requirements.txt` and `frontend/pnpm-lock.yaml`.

## 06 · Methodology

- **Plan first.** A written blueprint defined tiers (P0/P1/P2), a 20-hour sprint and a code freeze. Fees and feedback were promoted to P0 because they close real institutional loops.
- **Security before features.** The first commit carried the `.gitignore`, both pre-commit scanners (secrets and repository cleanliness), the environment templates and a written zero-leak policy:
  - secrets only in local `.env`
  - LLM calls server-side only
  - logs record provider name and status code, never keys
- **Isolation as a test suite.** The scope resolver is the single source of truth, and it was tested before any portal was built.
- **Deterministic synthetic data.** A documented generative model (ability, course difficulty, preparation, attendance) produces 4 terms of history for 160 students. Riya Verma, the demo student, has fixed traits so the demo is reproducible.
- **Verification.**
  - pytest covers the API.
  - Playwright crawls every screen as every role in both themes, failing on any console or API error.
  - A scripted run walks the full demo through the real UI.

### How COIT was built

COIT was built during SVC Buildathon 2026 by Abhijit Das, working with an AI coding assistant (Claude, by Anthropic). The division of work:

**My work.** I chose the problem (Problem Statement 01) and defined the product: three role-based portals (admin, professor, student) on one shared data model, with strict access isolation. I set the institute model, an IIT-style institute that uses real JoSAA closing ranks for admission chances, and the rules for the campus score (academics weighted highest; sports and cultural ranks institute-wide; department ranks on academics only). I wrote the security policy the project follows (no secrets in code, server-side AI calls only, secret scanning before every commit). I chose the visual direction and wrote the feature brief for the second version: course pages, study chat, learning paths, interview practice and the public institute site. I tested the platform through structured test plans and screen recordings, reported the failures, and decided what to fix, cut or keep.

**AI-assisted.** Most of the source code, tests, documentation drafts and screenshots were generated by the AI assistant from my specifications, then reviewed, tested and revised under my direction.

Every number in the docs comes from the running system or the test suite, and all demo data is labelled as synthetic.

## 07 · AI and ML

### Course-outcome forecasting

- **Target:** final course percentage.
- **Bands:** high risk < 40%, watch 40–55%, on track ≥ 55%.
- **Features:**
  - attendance %
  - early-assessment % (the first ~30% of course weight)
  - internal % so far
  - self-rated preparation (1–5)
  - prior CGPA
- **Two models:** an **early** model (no internal marks) and a **full** model, used once at least 50% of the course weight is assessed.
- **Selection:**
  - 5-fold CV over four algorithms
  - grid search on the winner
  - scored on a **frozen evaluation set** (20%, stratified, ids saved)
  - promoted only if it matches or beats the current champion on that same set
- **Governance:** rollback to any version, data and eval-set hashes, PSI and mean-shift drift (flag at PSI > 0.2 or a shift above 15%).
- **Explanations:** each prediction lists the top factors. Each factor is computed by substituting the class average for one feature and reporting the change in points.

| Model | Selected | MAE (points) | R² | Band accuracy | High-risk recall | CV MAE (ridge / tree / forest / boosting) |
|---|---|---|---|---|---|---|
| Full | Ridge (α 0.3) | 2.96 | 0.953 | 88.5% | 88.0% | 2.97 / 3.70 / 3.15 / 3.32 |
| Early | Ridge (α 0.3) | 4.03 | 0.907 | 88.2% | 84.3% | 4.00 / 4.63 / 4.29 / 4.56 |
| UCI benchmark, with period grades | Random forest | 4.29 | 0.855 | 84.3% | 95.6% | — |
| UCI benchmark, early features only | Random forest | 10.84 | 0.319 | 70.6% | 53.3% | — |

The UCI rows show the same pipeline on real public data (Cortez & Silva, 2008): strong once interim grades exist, weak from demographics alone. This is why COIT surfaces the early model's forecasts as "watch" signals, not verdicts.

### Relative grading

- **Weighted total:** absent counts as 0; excused is removed from that student's denominator.
- **Fail floor:** an absolute floor (default 35%) is applied first.
- **Bands:** percentile shares (default A+ 10, A 15, B 25, C 25, D 15, E 10), with the last band absorbing the remainder.
- **Ties:** equal totals share the higher grade.
- **Publishing:** versioned and audited. Marks are locked while grades are published.

### Opportunity match

`match % = round(100 × (0.75 · skill_fit + 0.25 · academic_fit))`, applied after eligibility gates on department, batch and minimum CGPA.

- **skill_fit:** the student's skill vector built from profile skills, the latest resume, and courses graded B or better, with partial credit for token overlap.
- **academic_fit:** a clipped linear function of CGPA minus the minimum CGPA.

Example: the CFD internship rises from 64% to 85% after the student adds "CFD, Python". It reaches 94% once the Heat Transfer grade is published.

### LLM router (the reliable-LLM contract)

- Providers are tried in order, and keys rotate.
- A key cools down for 60 s after HTTP 429 and is disabled after 401/403 (including Gemini's 400 "invalid key").
- Every answer is validated against a Pydantic schema, with one repair retry.
- Successful answers are cached in SQLite.
- When everything fails, a deterministic fallback answers and is labelled "Backup answer" in the UI.
- Prompt-injection hygiene: user content is wrapped in `<data>` blocks that the system prompt marks as data, and Copilot actions are whitelisted per role.
- Admins can switch any provider off (a chaos test) and send a probe to watch the failover.

### Other AI features

| Feature | Method | Fallback |
|---|---|---|
| Feedback summary | LLM over anonymised comments | Keyword themes plus suggestion templates |
| Resume | Deterministic ATS score (sections, role keywords, quantified impact, action verbs, length) plus LLM rewrites that use `[X]` placeholders | Template rewrites |
| Career narrative | LLM over role-fit facts | Templated narrative from the top role |
| Learning paths | LLM restricted to curated, link-checked resources | Gap-ordered weekly plan |
| Quizzes | LLM questions | Topic-recognition quiz |
| Interviews | Curated bank by role; LLM follow-ups and rubric | Heuristic rubric (depth, examples, numbers, answer signals) |
| Copilot | Answers only from role-scoped context | Intent rules per role |
| Study chat (course tutor) | Okapi BM25 retrieval over the course's own materials, split at their headings; the LLM answers and cites [M1], [M2]. When nothing in the materials matches well, Gemini answers with Grounding with Google Search and lists its web sources | The most relevant passage from the course materials, quoted as written |
| Personalised learning paths | LLM plan sized to the student's goal, topics, days, hours per week, focus types and level | Block-by-block plan built from the chosen topics and focus types |
| Resume-based interview questions | LLM questions about the candidate's own projects | Questions built from the resume's bullet points |
| Spoken answers | Browser records audio; Groq Whisper (`whisper-large-v3-turbo`) transcribes on the server | Browser speech recognition, then typing |

### Campus score

One number from 0 to 1000 that rewards balance, with academics first: academics 40%, technical and research 20%, sports 15%, cultural 15%, leadership and service 10%. Academics come from CGPA (70 points), attendance above 75% (20) and steady study on the platform (10). The other areas use a published points table by level (institute, inter-institute, national, international) and result, capped at 100 points per area per academic year so nobody can grind one area. Only claims verified by the Student Affairs office count. Department rankings use academics only; the other rankings are institute-wide.

### Question-wise review

Each conducted assessment has a question paper with marks, a model answer and the usual mistake. When an instructor records only a total, the review spreads that total across the questions in a fixed, reproducible way and says so on the page.

## 08 · Datasets

| Data | Source | Size |
|---|---|---|
| JoSAA opening/closing ranks, 2024–2026 final rounds | Official JoSAA portal (collected through its own web form) | 36,141 rows · 138 institutes |
| Career roles | Curated, with O*NET references, plus 3 core-engineering roles | 21 roles · 59 skills |
| Learning resources | Free public material, every link checked | 99 |
| Interview questions | Written for the project | 106 |
| UCI Student Performance; UCI Dropout | CC BY 4.0 | 649 + 4,424 rows |
| Institute data | Synthetic, deterministic (seed 42) | 160 students, 12 faculty, 192 offerings, 1,440 historical grades, 300 applicants |

- **Synthetic data statement:** every person, company (labelled "(demo)"), payment and applicant is synthetic. No real personal data is used.
- **Feedback privacy:** feedback content is stored without any student link, and released only at five or more responses.

## 09 · APIs and external services

| Service | Use | Required? |
|---|---|---|
| Gemini, Groq, NVIDIA NIM, OpenRouter, Anthropic | Text generation through the router | No. Offline fallbacks cover every feature |
| Ollama (local) | Optional on-device model | No |
| Web Speech API (browser) | Spoken interview answers in Chrome | No. Typing works everywhere |

There is no payment gateway (payments are simulated) and no third-party analytics.

## 10 · Screenshots

See `docs/screenshots/`. Each screen comes in `-light.jpg` and `-dark.jpg`:

- public site: home, admission chances, academic calendar, sign-in
- professor: courses, risk, marks, grading, study materials, feedback, the isolation 404
- student: home, course page, study chat, question-wise review, learning plan, campus score, opportunity match, fees
- admin: overview, fees, admissions, activities, institute website, MLOps, AI reliability

## 11 · Challenges

See `docs/challenges.log`. Highlights:

- **Unrealistic history.** The first synthetic history had a 40% fail rate, so the generative model was re-tuned.
- **Rank scales.** JEE Main and JEE Advanced ranks were being mixed; the admission engine now asks which exam a rank comes from.
- **Provider surprises.** Gemini reports a bad key as HTTP 400, and two NVIDIA models reached end of life. The router and defaults now handle both.
- **Session loop.** A stale-session redirect loop was fixed.
- **Stale fallbacks.** Fallback feedback summaries are now refreshed once a live model is available.

## 12 · Future work

- Question-wise mark entry for instructors, so the review uses recorded marks everywhere.
- Importers for an institute's real records, and PostgreSQL for large deployments.


- Webcam face check-in, with on-device embeddings and consent.
- A 3D study hall and forums.
- A real payment gateway through a regulated provider, with webhooks.
- SSO with the institute's identity provider.
- Postgres with row-level security as a second isolation layer.
- Calibrated probabilities and fairness audits per department and category.
- Retraining on each publish event, with human approval before promotion.
- Mobile app.
- Hindi and regional-language support in the Copilot.
