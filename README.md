# Campus OS

**One platform for students, professors and the admin office — academics, careers, fees and AI guidance, with strict data isolation.**

Built for SVC Buildathon 2026, Problem Statement 01: *AI-Powered Education & Career Intelligence Platform*.

---

## What it does

| Portal | Highlights |
|---|---|
| **Public site** | The institute's home page with rankings, news and the academic calendar · a B.Tech admission-chance checker on the institute's own JoSAA closing ranks · one sign-in page for every portal |
| **Student** | A page for every course (type a code such as CHL501 in the top bar): notes, tutorials and past papers, marks with question-wise review, attendance and in-class check-in · a **study chat** docked beside the materials that answers from the course notes with citations and searches the web when they run out · personalised learning paths (goal, length, hours, focus) with their own tutor chat · course-wise forecasts with the top reasons behind each number · attendance and marks · profile (interests, skills, goal, preparation level) that re-drives every recommendation · careers with a skill-gap matrix · resume ATS score with rewrite suggestions and a builder · short and long learning paths with quizzes · mock interviews (typed or spoken, optionally built on your own resume) with a rubric · on-campus and corporate opportunities ranked by match % with one-click apply and a status tracker · simulated fee payments with receipts · waiver requests · anonymous course feedback · a **campus score** (academics 40%, technical 20%, sports 15%, cultural 15%, leadership 10%) with published points rules, institute-wide and department rankings |
| **Professor** | Only their own courses: roll call, CSV import and live 6-digit attendance codes · spreadsheet-style marks grid with paste-from-Excel validation · relative grading with live curve and histogram, publish/unpublish, CSV and PDF grade sheets · anonymous feedback released only at five or more responses, with sentiment and an AI summary · **study materials** (upload PDF, Word or notes; the study chat answers from them) · research/lab/TA openings and their applicants |
| **Admin / placement cell** | Institute KPIs · student and faculty directories · course assignment · invoices, offline payments with a verification step, simulated payments, waiver queue with mandatory remarks · admissions: this cycle's applicants and a candidate check against the institute's own JoSAA closing ranks · corporate drives and applicant status · placement funnel · MLOps (registry, champion/challenger, drift, rollback, external benchmark) · AI reliability panel with a chaos switch · audit log · **institute website** editor (details, rankings, news, calendar) · verification of students' sports, cultural, technical and leadership claims |
| **Everywhere** | A Copilot panel (Ctrl+K) whose context is built only from what the signed-in user may see |

## Architecture

```
Browser ── Next.js 16 (App Router, client pages) ──rewrite /api/*──► FastAPI ──► SQLite (WAL)
                    proxy.ts: role-tree redirects (UX)          │  scope resolver (single source of isolation)
                                                                 ├─ services: grading, matching, fees, feedback, admission …
                                                                 ├─ ML: scikit-learn pipeline + model registry
                                                                 └─ LLMRouter: Gemini → Groq → NVIDIA → OpenRouter → Anthropic → Ollama → offline fallback
```

- **Isolation:** every faculty and student query goes through `backend/app/authz/scope.py`. Out-of-scope objects return **404**, wrong roles **403**, anonymous **401**. `backend/tests/test_isolation.py` proves it.
- **Reliable AI:** one router for every AI feature, with key rotation and cool-downs, Pydantic validation with one repair retry, a response cache and a rule-based fallback. The whole app works with **no API keys**, and the UI labels backup answers.
- **Explainable forecasts:** ridge, decision tree, random forest and gradient boosting are compared by 5-fold CV. The winner is tuned, scored on a frozen evaluation set, and promoted only if it beats the current champion. Each prediction shows its top factors relative to the class average.
- **Privacy:** feedback content has no student link and needs at least five responses. Payments are simulated, with no card, UPI or bank fields. The session is an httpOnly cookie, and the browser never sees a backend URL or key.

## Quick start (Windows)

Double-click **`scripts\setup.cmd`** once, then **`scripts\run.cmd`** to start. Setup finds Python 3.12+ and Node.js 20.9+ and offers to install them with winget if missing. It also creates the virtual environment, installs packages, generates `backend\.env` secrets and enables the git hooks. Run opens two windows (API on :8000, web on :3000) and launches the browser when both are ready.

From a terminal, the same steps are `powershell -ExecutionPolicy Bypass -File scripts\setup.ps1` and `...\run.ps1`.

Open http://localhost:3000, choose **Sign in to your portal**, pick Student, Professor or Administration, and type any email and password: this deployment runs in demonstration mode with sample accounts.

| Portal | Sample account it opens |
|---|---|
| Professor | Prof. Ananya Rao — Chemical Engineering, three courses |
| Student | Riya Verma — 24CHE007, semester 5 |
| Admin | Kiran Bose — Registrar |

The first start seeds deterministic demo data and trains the models (about 10 s). Run `scripts\reset_demo.ps1` to start over.

**Optional AI keys:** put them only in `backend\.env` (comma-separate several keys per provider). Then run `backend\.venv\Scripts\python.exe -m app.llm.healthcheck` from `backend\`. It reports provider names and status codes, never keys.

**macOS / Linux:** `python -m venv backend/.venv && backend/.venv/bin/pip install -r backend/requirements.txt`, copy `backend/.env.example` to `backend/.env` (set `JWT_SECRET`), then `cd backend && .venv/bin/uvicorn app.main:app --port 8000` and `cd frontend && pnpm install && pnpm dev`.

## Putting it online

See **[docs/DEPLOY.md](docs/DEPLOY.md)**: a free route (API on Render, web app on Vercel) and an always-on route (one server with Docker Compose), plus the checklist for a real institute.

## Checks

```powershell
powershell -ExecutionPolicy Bypass -File scripts\check.ps1
```

This runs the pytest suite (isolation, grading, fees, matching and end-to-end flows on fallbacks), the TypeScript check, and two scanners:
- `check_secrets.py` blocks key patterns and staged `.env` files.
- `check_clean_repo.py` enforces repository cleanliness.

Both scanners also run as git hooks before every commit.

## Walkthrough (about 4 minutes)

1. **Public site:** the home page shows rankings, news and the academic calendar. *Admissions* checks a JEE (Advanced) rank against the institute's closing ranks.
2. **Professor:** *Sign in to your portal* → Professor → any email and password. Prof. Ananya Rao sees only her three courses; `/faculty/courses/1` reads "You don't teach this course" (the API returned 404).
3. **Grading and materials:** in CHL501, paste `docs/demo/heat_transfer_endsem.tsv` into Marks → End-sem, publish grades from Grading, and add a note in Study materials.
4. **Student:** switch to Riya. Open CHL501 → *Study this course* and ask the tutor a question; it cites the course notes. Open a question-wise review from CHL502 → Marks.
5. **Learning and careers:** make a personalised plan in Learning paths, apply to the CFD lab internship, and practise a resume-based mock interview by voice.
6. **Progress:** the campus score with its weighted areas and published rules.
7. **Admin:** verify an achievement claim, publish news on the institute website, approve a fee waiver with remarks, and switch an AI provider off in AI reliability to watch the next one answer.

## Repository layout

```
backend/   FastAPI app (app/), tests/, benchmark data, model registry (artefacts git-ignored)
frontend/  Next.js app (app/ routes, components/, lib/, styles/)
data/reference/  official closing ranks and curated career, resource and question data (see SOURCES.md)
docs/demo/ sample files for the walkthrough
scripts/   setup, run, reset, checks, secret and cleanliness scanners, packaging
```

## How it was built

Built during SVC Buildathon 2026 by Abhijit Das with an AI coding assistant (Claude, by Anthropic). I defined the product, architecture, institute model, scoring rules, security policy and design direction, and tested and directed every change; most of the code was generated by the assistant from my specifications. Details: [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md), section 06.

## Honest limits

- All people, companies, payments and applicants are synthetic. Forecasts are trained on synthetic history and also benchmarked on a public UCI dataset.
- Admission outputs are guidance from past closing ranks, not predictions of allotment.
- The payment flow is simulated. Connecting a real gateway would need a regulated provider and server-side webhooks.

Licences and data sources: see [THIRD_PARTY.md](THIRD_PARTY.md).
