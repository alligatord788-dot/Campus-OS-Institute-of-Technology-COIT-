# Campus OS

**One platform for students, professors and the admin office — academics, careers, fees and AI guidance, with strict data isolation.**

Built for SVC Buildathon 2026, Problem Statement 01: *AI-Powered Education & Career Intelligence Platform*.

---

## What it does

| Portal | Highlights |
|---|---|
| **Student** | Course-wise forecasts with the top reasons behind each number · attendance and marks · profile (interests, skills, goal, preparation level) that re-drives every recommendation · careers with a skill-gap matrix · resume ATS score with rewrite suggestions and a builder · short and long learning paths with quizzes · mock interviews (typed or spoken) with a rubric · on-campus and corporate opportunities ranked by match % with one-click apply and a status tracker · simulated fee payments with receipts · waiver requests · anonymous course feedback · streaks, rating, ranks and leaderboards |
| **Professor** | Only their own courses: roll call, CSV import and live 6-digit attendance codes · spreadsheet-style marks grid with paste-from-Excel validation · relative grading with live curve and histogram, publish/unpublish, CSV and PDF grade sheets · anonymous feedback released only at five or more responses, with sentiment and an AI summary · research/lab/TA openings and their applicants |
| **Admin / placement cell** | Institute KPIs · student and faculty directories · course assignment · invoices, offline payments with a verification step, simulated payments, waiver queue with mandatory remarks · admission assistant on official JoSAA and MCC closing ranks · corporate drives and applicant status · placement funnel · MLOps (registry, champion/challenger, drift, rollback, external benchmark) · AI reliability panel with a chaos switch · audit log |
| **Public** | "Check your chances" for JEE Main, JEE Advanced and NEET aspirants |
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

Open http://localhost:3000 and use the **demo role switcher** on the sign-in page.

| Role | Demo account |
|---|---|
| Professor | Prof. Ananya Rao — Chemical Engineering, three courses |
| Student | Riya Verma — 24CHE007, semester 5 |
| Admin | Kiran Bose — Registrar |

The first start seeds deterministic demo data and trains the models (about 10 s). Run `scripts\reset_demo.ps1` to start over.

**Optional AI keys:** put them only in `backend\.env` (comma-separate several keys per provider). Then run `backend\.venv\Scripts\python.exe -m app.llm.healthcheck` from `backend\`. It reports provider names and status codes, never keys.

**macOS / Linux:** `python -m venv backend/.venv && backend/.venv/bin/pip install -r backend/requirements.txt`, copy `backend/.env.example` to `backend/.env` (set `JWT_SECRET`), then `cd backend && .venv/bin/uvicorn app.main:app --port 8000` and `cd frontend && pnpm install && pnpm dev`.

## Checks

```powershell
powershell -ExecutionPolicy Bypass -File scripts\check.ps1
```

This runs the pytest suite (isolation, grading, fees, matching and end-to-end flows on fallbacks), the TypeScript check, and two scanners:
- `check_secrets.py` blocks key patterns and staged `.env` files.
- `check_clean_repo.py` enforces repository cleanliness.

Both scanners also run as git hooks before every commit.

## Demo walkthrough (about 4 minutes)

1. **Professor:** sign in as Prof. Ananya Rao, who sees only her three courses. Open `/faculty/courses/1` and the page reads "You don't teach this course" (the API returned 404).
2. **Grading:** in CHL501 Heat Transfer, open Marks → End-sem → *Paste from Excel*, paste `docs/demo/heat_transfer_endsem.tsv`, and save. In Grading, move the A+ slider and watch the histogram, then publish.
3. **Feedback:** CHL501 shows 9 anonymous responses with sentiment and suggestions. CHP701 shows "Needs 5 responses".
4. **Student:** switch to Riya. Her new grade and CGPA appear, and CHL502 is on *Watch* with its reasons. In Profile, add "CFD, Python". The CFD lab internship match rises (about 64% → 85%+). Apply, and use *Prepare for this role*.
5. **Fees:** pay the overdue invoice with simulated UPI and download the watermarked demo receipt.
6. **Admin:** approve a waiver with remarks, shortlist a corporate applicant (Riya's tracker updates), and evaluate a JEE rank (Safe / Target / Reach).
7. **MLOps and reliability:** train a challenger and run a drift check. Switch off a provider in AI reliability and send a test request, which is answered by the next provider or the fallback.

## Repository layout

```
backend/   FastAPI app (app/), tests/, benchmark data, model registry (artefacts git-ignored)
frontend/  Next.js app (app/ routes, components/, lib/, styles/)
data/reference/  official closing ranks and curated career, resource and question data (see SOURCES.md)
docs/demo/ sample files for the walkthrough
scripts/   setup, run, reset, checks, secret and cleanliness scanners, packaging
```

## Honest limits

- All people, companies, payments and applicants are synthetic. Forecasts are trained on synthetic history and also benchmarked on a public UCI dataset.
- Admission outputs are guidance from past closing ranks, not predictions of allotment.
- The payment flow is simulated. Connecting a real gateway would need a regulated provider and server-side webhooks.

Licences and data sources: see [THIRD_PARTY.md](THIRD_PARTY.md).
