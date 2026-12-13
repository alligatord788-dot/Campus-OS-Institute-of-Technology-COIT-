# Reference data: sources and provenance

Prepared on **11 Dec 2026**, before the SVC Buildathon 2026 start (13 Dec), with organiser approval for collecting public reference data. This folder contains **data only**: no application code, UI or trained models.
Use this file for section 08 of the documentation ("Dataset Information").

| File | What it is | Rows / items | Source |
|---|---|---|---|
| `josaa_closing_ranks.csv` | JoSAA opening and closing ranks, **final round** of 2024 (R5), 2025 (R6) and 2026 (R5), every institute, program, quota, seat type and gender pool | 36,141 rows · 138 institutes | Official JoSAA portal (see below) |
| `roles.json` | 18 career role profiles with weighted skills, tools, entry titles and portfolio signals; shared vocabulary of 59 skills | 18 roles | Team-curated; O*NET SOC codes as occupational reference |
| `resources.json` | Free learning resources tagged by skill, type, level and estimated hours; every URL checked on 11 Dec 2026 | 99 resources covering all 59 skills | Official docs, NPTEL, MIT OCW, Kaggle Learn, MDN, web.dev and others (URL in each row) |
| `question_bank.json` | Original interview questions with difficulty, answer signals and follow-ups, used only as the offline fallback | 106 questions | Written by the team; not copied from any question bank |

## JoSAA (JEE Main / Advanced counselling)

Campus OS uses the IIT rows (all-India quota, final round) to model this institute's own closing ranks for its four B.Tech programmes (`backend/app/services/admission.py`, `campus_cutoffs`). An institute that deploys Campus OS replaces these with its own JoSAA results.


- **2024 and 2025:** "Opening and Closing Ranks in previous years", https://josaa.admissions.nic.in/applicant/seatmatrix/openingclosingrankarchieve.aspx. The form was set to Year → final round → Institute Type ALL → Institute ALL → Program ALL → Seat Type ALL.
- **2026:** "Opening and Closing Ranks 2026", https://josaa.admissions.nic.in/Applicant/SeatAllotmentResult/currentorcr.aspx, round 5 (final), same filters.
- **Collection method:** filled in through the portal's own web form in a browser and saved as displayed, with no scraping that bypasses the site's controls. The raw downloads are kept locally and are not committed.
- **Cleaning:**
  - adds `year`, `round` and `institute_type` (IIT, NIT incl. IIEST, IIIT, GFTI)
  - splits `program` into `branch` and `program_detail`
  - ranks with a `P` suffix (preparatory-course ranks) are kept as numbers with a `*_preparatory` flag
  - no rows were dropped except 2 blank rows
- **Rank semantics:** OPEN ranks are CRL; OBC-NCL, SC and ST seats use category ranks, as JoSAA states on the page.

## Roles, resources and questions

- `roles.json`: the skills, weights (1–3) and portfolio signals are the team's editorial judgement, informed by public job descriptions. `onet_soc_ref` points to the closest O*NET-SOC occupation (https://www.onetonline.org/) for reference only.
- `resources.json`: all resources are free to access. Every URL was requested on 11 Dec 2026 and returned HTTP 200, or was confirmed by another check noted in `verified_by`. Re-check links before the demo.
- `question_bank.json`: original wording. `good_answer_signals` are rubric hints for the offline scorer and the LLM evaluator.

## Licence and use

JoSAA data are public notices published by a Government of India counselling authority, used here for non-commercial educational purposes and attributed above. The platform's admission probabilities are **guidance only**, not a prediction or guarantee of allotment.
