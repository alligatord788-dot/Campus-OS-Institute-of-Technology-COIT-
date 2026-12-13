"""Mock interview: question selection from the bank (or LLM), turn-by-turn follow-ups, rubric scoring (§10.3)."""
from __future__ import annotations

import random
import re

from ..llm.router import data_block, get_router
from ..llm.schemas import InterviewQuestionsOut, InterviewRubricOut, InterviewTurnOut, ResumeQuestionsOut
from .learning import bank

N_QUESTIONS = 5


def pick_questions(role_id: str | None, role_title: str, seed: int) -> list[dict]:
    rng = random.Random(seed)
    qs = bank()
    specific = [q for q in qs if role_id and role_id in q["roles"] and q["type"] == "technical"]
    general = [q for q in qs if "*" in q["roles"] and q["type"] == "behavioural"]
    hr = [q for q in qs if q["type"] == "hr"]
    rng.shuffle(specific)
    rng.shuffle(general)
    picked = specific[:3] + general[:1] + hr[:1]
    if len(picked) < N_QUESTIONS:
        picked += general[1:1 + N_QUESTIONS - len(picked)]
    return [{"id": q["id"], "question": q["question"], "signals": q.get("good_answer_signals", []),
             "follow_ups": q.get("follow_ups", []), "source": "bank"} for q in picked[:N_QUESTIONS]]


def questions(role_id: str | None, role_title: str, ctx: dict, seed: int) -> tuple[list[dict], dict]:
    from_bank = pick_questions(role_id, role_title, seed)
    if role_id and any(q for q in bank() if role_id in q["roles"]):
        return from_bank, {"provider": "question_bank", "model": "curated", "degraded": False, "cached": False}
    # Roles without bank coverage (e.g. core engineering): ask the LLM, fall back to general bank questions.
    res = get_router().generate(
        "interview_questions",
        "Write 5 interview questions for a fresher: 3 technical questions specific to the role, 1 behavioural, 1 HR. "
        "Each must be answerable verbally in 2 minutes.",
        f"Role: {role_title}\nCandidate skills: {ctx.get('skills')}",
        InterviewQuestionsOut, lambda: {"questions": [q["question"] for q in from_bank]}, cache=False)
    qs = [{"id": f"G{i}", "question": q, "signals": [], "follow_ups": [], "source": "generated"} for i, q in enumerate(res.data.questions)]
    return qs, res.meta()


def resume_questions(resume_text: str, role_title: str, n: int = 2) -> tuple[list[dict], dict]:
    """Questions an interviewer would ask about the candidate's own projects and experience."""
    from .resume import bullets
    picks = [b for b in bullets(resume_text) if len(b.split()) >= 6][:6]

    def fb() -> dict:
        qs = [f"Walk me through this from your resume: \"{b[:140]}\". What was your part, and what would you do differently?" for b in picks[:n]]
        if len(qs) < n:
            qs.append("Pick the project on your resume you are proudest of. What problem did it solve and how did you measure success?")
        return {"questions": qs[:n]}
    res = get_router().generate(
        "interview_resume",
        f"You are interviewing a fresher for {role_title}. Write {n} probing questions about specific projects, internships or "
        "achievements in the resume: ask about their own contribution, decisions, numbers and what they learned. Quote the item briefly.",
        data_block("resume", resume_text, 5000), ResumeQuestionsOut, fb, cache=False)
    return [{"id": f"R{i}", "question": q, "signals": ["specific contribution", "numbers or results", "reflection"],
             "follow_ups": ["What numbers can you share about the result?"], "source": "resume"} for i, q in enumerate(res.data.questions[:n])], res.meta()


def follow_up(question: dict, answer: str) -> tuple[dict, dict]:
    def fb() -> dict:
        fu = question.get("follow_ups") or ["Can you give a concrete example from a project or course?"]
        short = len(answer.split()) < 25
        return {"acknowledgement": "Thanks — could you go a little deeper?" if short else "Thanks, that is clear.",
                "follow_up": fu[0] if not short else "Can you walk me through a specific example, step by step?"}

    res = get_router().generate(
        "interview_turn", "You are a friendly interviewer. Acknowledge the answer in one short sentence, then ask one follow-up "
        "that probes the weakest part of the answer.",
        f"Question: {question['question']}\n" + data_block("answer", answer[:2000]), InterviewTurnOut, fb, cache=False)
    return res.data.model_dump(), res.meta()


def _heuristic(transcript: list[dict]) -> dict:
    answers = [t.get("answer", "") for t in transcript if t.get("answer")]
    if not answers:
        return {"score": 0, "communication": 0, "technicalAccuracy": 0, "problemSolving": 0, "strengths": [],
                "improvements": ["Answer the questions to get feedback."], "nextSteps": ["Retry the interview."]}
    words = [len(a.split()) for a in answers]
    avg = sum(words) / len(words)
    hits = 0
    for t in transcript:
        sig = " ".join(t.get("signals", [])).lower()
        keys = {w for w in re.findall(r"[a-z]{5,}", sig)}
        hits += sum(1 for k in keys if k in t.get("answer", "").lower())
    examples = sum(1 for a in answers if re.search(r"\b(for example|in my project|i built|we built|i used|when i)\b", a.lower()))
    numbers = sum(1 for a in answers if re.search(r"\d", a))
    comm = min(10, round(3 + min(avg, 120) / 20 + (1 if examples else 0)))
    tech = min(10, round(3 + hits * 0.8 + numbers * 0.5))
    ps = min(10, round(3 + examples * 1.2 + (1 if avg > 50 else 0)))
    strengths, improvements = [], []
    (strengths if avg >= 40 else improvements).append("Answers have good depth" if avg >= 40 else "Answers are short; aim for 60–120 words")
    (strengths if examples else improvements).append("Uses concrete examples" if examples else "Back each answer with a specific example (STAR)")
    (strengths if numbers else improvements).append("Quantifies results" if numbers else "Add numbers: scale, accuracy, time saved")
    return {"score": round((comm + tech + ps) / 30 * 100), "communication": comm, "technicalAccuracy": tech, "problemSolving": ps,
            "strengths": strengths or ["Completed every question"], "improvements": improvements or ["Keep practising under time pressure"],
            "nextSteps": ["Re-answer your weakest question aloud with the STAR structure", "Do one more mock interview this week"]}


def score(role_title: str, transcript: list[dict]) -> tuple[dict, dict]:
    convo = "\n".join(f"Q: {t['question']}\nA: {t.get('answer', '')}" for t in transcript)
    res = get_router().generate(
        "interview_rubric",
        "Score this fresher interview. communication, technicalAccuracy, problemSolving are 0-10; score is 0-100. "
        "List 2-3 strengths, 2-3 improvements and 2 next steps, each grounded in what the candidate actually said.",
        f"Role: {role_title}\n" + data_block("transcript", convo, limit=8000), InterviewRubricOut, lambda: _heuristic(transcript),
        cache=False)
    return res.data.model_dump(), res.meta()
