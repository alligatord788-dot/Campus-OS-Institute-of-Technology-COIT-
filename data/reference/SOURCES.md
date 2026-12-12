# Reference data: sources and provenance

Prepared on **11 Dec 2026**, before the SVC Buildathon 2026 start (13 Dec), with organiser approval for collecting public reference data. This folder contains **data only**: no application code, UI or trained models.
Use this file for section 08 of the documentation ("Dataset Information").

| File | What it is | Rows / items | Source |
|---|---|---|---|
| `josaa_closing_ranks.csv` | JoSAA opening and closing ranks, **final round** of 2024 (R5), 2025 (R6) and 2026 (R5), every institute, program, quota, seat type and gender pool | 36,141 rows · 138 institutes | Official JoSAA portal (see below) |
| `mcc_closing_ranks.csv` | NEET UG (MCC) allotment ranks aggregated to opening/closing rank per institute × course × quota × allotted category, for Round 1 and Round 3 of 2024 and 2025 | 10,797 groups (from 128,957 extracted PDF table rows) | Official MCC result PDFs (see below) |
| `roles.json` | 18 career role profiles with weighted skills, tools, entry titles and portfolio signals; shared vocabulary of 59 skills | 18 roles | Team-curated; O*NET SOC codes as occupational reference |
| `resources.json` | Free learning resources tagged by skill, type, level and estimated hours; every URL checked on 11 Dec 2026 | 99 resources covering all 59 skills | Official docs, NPTEL, MIT OCW, Kaggle Learn, MDN, web.dev and others (URL in each row) |
| `question_bank.json` | Original interview questions with difficulty, answer signals and follow-ups, used only as the offline fallback | 106 questions | Written by the team; not copied from any question bank |

## JoSAA (JEE Main / Advanced counselling)

- **2024 and 2025:** "Opening and Closing Ranks in previous years", https://josaa.admissions.nic.in/applicant/seatmatrix/openingclosingrankarchieve.aspx. The form was set to Year → final round → Institute Type ALL → Institute ALL → Program ALL → Seat Type ALL.
- **2026:** "Opening and Closing Ranks 2026", https://josaa.admissions.nic.in/Applicant/SeatAllotmentResult/currentorcr.aspx, round 5 (final), same filters.
- **Collection method:** filled in through the portal's own web form in a browser and saved as displayed, with no scraping that bypasses the site's controls. The raw downloads are kept locally and are not committed.
- **Cleaning:**
  - adds `year`, `round` and `institute_type` (IIT, NIT incl. IIEST, IIIT, GFTI)
  - splits `program` into `branch` and `program_detail`
  - ranks with a `P` suffix (preparatory-course ranks) are kept as numbers with a `*_preparatory` flag
  - no rows were dropped except 2 blank rows
- **Rank semantics:** OPEN ranks are CRL; OBC-NCL, SC and ST seats use category ranks, as JoSAA states on the page.

## MCC (NEET UG All India counselling)

Source PDFs (official MCC CDN, linked from https://mcc.nic.in/archive-ug/):

| Year · round | URL |
|---|---|
| 2025 · Round 1 final result | https://cdnbbsr.s3waas.gov.in/s3e0f7a4d0ef9b84b83b693bbf3feb8e6e/uploads/2025/08/20250813289226788.pdf |
| 2025 · Round 3 final allotment | https://cdnbbsr.s3waas.gov.in/s3e0f7a4d0ef9b84b83b693bbf3feb8e6e/uploads/2025/10/202510231856675154.pdf |
| 2024 · Round 1 final result | https://cdnbbsr.s3waas.gov.in/s3e0f7a4d0ef9b84b83b693bbf3feb8e6e/uploads/2024/08/2024082536.pdf |
| 2024 · Round 3 final allotment | https://cdnbbsr.s3waas.gov.in/s3e0f7a4d0ef9b84b83b693bbf3feb8e6e/uploads/2024/10/FinalAllotmentStatusUG_R3_111024_Com_compressed.pdf |

**Method:**
- Tables were extracted from every page with pdfplumber.
- Round 1 rows marked "Allotted" and Round 3 rows with a Round 3 allotment were grouped by (year, round, quota, institute, course, allotted category).
- `opening_rank` = minimum allotted rank, `closing_rank` = maximum, `n_allotted` = count.

**Normalisation:**
- Quota names are mapped to MCC's own legend, which repairs words split across PDF line breaks.
- Categories are mapped to OPEN, EWS, OBC, SC and ST, with a "(PwD)" suffix where it applies.
- `institute_name` is the first two comma-separated parts of MCC's full institute string. The full string is kept in `institute`.

**Known limitations (state these in the docs):**
1. In the Round 3 PDF, candidates who kept an earlier-round seat carry no category, so Round 3 closing ranks cover only seats allotted in Round 3. Round 1 data fills in colleges that filled up in Round 1. The app should use the latest available round for each group.
2. 2024 ranks contain tie-break decimals (for example 1.01). They are kept as given.
3. Institute name spellings vary between rounds and years, so a few colleges may appear as two near-duplicate names. Match on the normalised name at build time if needed.
4. 2026 MCC rounds are not included. The final 2026 main-round PDFs were not in the archive as of 11 Dec 2026.

**Sanity check (OPEN, MBBS):** AIIMS New Delhi closes at rank 47 (2024) and 48 (2025) under Open Seat Quota. Maulana Azad Medical College closes at 145 (2024) and 103 (2025) under the All India quota.

## Roles, resources and questions

- `roles.json`: the skills, weights (1–3) and portfolio signals are the team's editorial judgement, informed by public job descriptions. `onet_soc_ref` points to the closest O*NET-SOC occupation (https://www.onetonline.org/) for reference only.
- `resources.json`: all resources are free to access. Every URL was requested on 11 Dec 2026 and returned HTTP 200, or was confirmed by another check noted in `verified_by`. Re-check links before the demo.
- `question_bank.json`: original wording. `good_answer_signals` are rubric hints for the offline scorer and the LLM evaluator.

## Licence and use

JoSAA and MCC data are public notices published by Government of India counselling authorities, used here for non-commercial educational purposes and attributed above. The platform's admission probabilities are **guidance only**, not a prediction or guarantee of allotment.
