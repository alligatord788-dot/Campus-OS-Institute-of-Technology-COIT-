# Third-party software and data

## Datasets
| Data | Source | Use in Campus OS |
|---|---|---|
| JoSAA opening and closing ranks, 2024–2026 final rounds | Joint Seat Allocation Authority, josaa.nic.in (public) | Admission assistant and "Check your chances" (JEE) |
| MCC UG allotment results, 2024–2025 rounds 1 and 3 | Medical Counselling Committee, mcc.nic.in (public) | NEET option finder |
| Student Performance dataset (Portuguese course) | Cortez, P. & Silva, A. (2008), UCI Machine Learning Repository, CC BY 4.0 | External benchmark for the forecasting pipeline |
| Predict Students' Dropout and Academic Success | Realinho, V., Vieira Martins, M., Machado, J. & Baptista, L. (2021), UCI Machine Learning Repository, CC BY 4.0 | Reference benchmark data |
| Career role profiles | Prepared for this project; skill lists cross-checked against O*NET occupation references (public) | Careers, skill gaps |
| Learning resources | Free public material (NPTEL, MIT OCW, Kaggle Learn, MDN, web.dev, official documentation), links checked on 11 Dec 2026 | Learning paths |
| Interview question bank | Written for this project | Mock interviews |

See `data/reference/SOURCES.md` for per-file provenance and limitations. All students, professors, companies, payments and applicants in the demo are synthetic.

## Backend (Python)
FastAPI, Uvicorn, SQLAlchemy, Pydantic, python-dotenv, python-multipart (MIT / BSD) · argon2-cffi (MIT) · PyJWT (MIT) · httpx (BSD) · NumPy, pandas, scikit-learn (BSD) · pypdf (BSD) · python-docx (MIT) · ReportLab (BSD) · vaderSentiment (MIT) · pytest (MIT)

## Frontend (JavaScript)
Next.js, React (MIT) · Recharts (MIT) · lucide-react (ISC) · Fontsource Manrope and JetBrains Mono (SIL Open Font License 1.1) · TypeScript (Apache-2.0)

## AI providers (optional, configured by the operator)
Google Gemini, Groq, NVIDIA NIM, OpenRouter, Anthropic and a local Ollama server can be enabled with the operator's own keys. Each provider's terms apply. Without keys, every AI feature uses its built-in rule-based fallback.
