from __future__ import annotations

import csv
import re
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List
from uuid import uuid4

from docx import Document
from pypdf import PdfReader


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"


SKILL_KEYWORDS = [
    "python",
    "fastapi",
    "flask",
    "django",
    "rest api",
    "sql",
    "postgresql",
    "mysql",
    "mongodb",
    "docker",
    "kubernetes",
    "aws",
    "azure",
    "gcp",
    "linux",
    "ci/cd",
    "git",
    "machine learning",
    "langchain",
    "gemini",
    "openai",
    "react",
    "angular",
    "typescript",
    "javascript",
    "java",
    "c++",
]


def extract_text_from_resume(filename: str, file_bytes: bytes) -> str:
    filename = filename.lower()

    if filename.endswith(".pdf"):
        reader = PdfReader(BytesIO(file_bytes))
        text = []
        for page in reader.pages:
            text.append(page.extract_text() or "")
        return "\n".join(text)

    if filename.endswith(".docx"):
        document = Document(BytesIO(file_bytes))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)

    if filename.endswith(".txt"):
        return file_bytes.decode("utf-8", errors="ignore")

    raise ValueError("Unsupported file type. Please upload PDF, DOCX, or TXT.")


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def extract_skills(text: str) -> List[str]:
    normalized = normalize_text(text)
    found = []

    for skill in SKILL_KEYWORDS:
        if skill in normalized:
            found.append(skill)

    return sorted(set(found))


def extract_years_of_experience(text: str) -> float:
    normalized = normalize_text(text)

    matches = re.findall(r"(\d+(?:\.\d+)?)\+?\s*(?:years|yrs)", normalized)

    if not matches:
        return 0.0

    return max(float(match) for match in matches)


def calculate_resume_match(
    resume_text: str,
    job_description: str,
) -> Dict[str, Any]:
    resume_skills = set(extract_skills(resume_text))
    jd_skills = set(extract_skills(job_description))

    matched_skills = resume_skills & jd_skills
    missing_skills = jd_skills - resume_skills

    if jd_skills:
        skill_score = len(matched_skills) / len(jd_skills)
    else:
        skill_score = 0

    resume_years = extract_years_of_experience(resume_text)
    jd_years = extract_years_of_experience(job_description)

    if jd_years == 0:
        experience_score = 1
    else:
        experience_score = min(resume_years / jd_years, 1)

    resume_words = set(normalize_text(resume_text).split())
    jd_words = set(normalize_text(job_description).split())

    keyword_overlap = 0
    if jd_words:
        keyword_overlap = len(resume_words & jd_words) / len(jd_words)

    final_score = round(
        (
            skill_score * 0.70
            + experience_score * 0.20
            + keyword_overlap * 0.10
        )
        * 100,
        2,
    )

    recommendation = "schedule_interview" if final_score >= 80 else "do_not_schedule"

    return {
        "match_score": final_score,
        "recommendation": recommendation,
        "resume_skills": sorted(resume_skills),
        "jd_required_skills": sorted(jd_skills),
        "matched_skills": sorted(matched_skills),
        "missing_skills": sorted(missing_skills),
        "resume_years": resume_years,
        "jd_required_years": jd_years,
        "score_breakdown": {
            "skills_weight": "70%",
            "experience_weight": "20%",
            "keyword_overlap_weight": "10%",
        },
    }


def schedule_resume_interview(
    candidate_name: str,
    candidate_email: str,
    job_title: str,
    match_score: float,
) -> Dict[str, Any]:
    DATA_DIR.mkdir(exist_ok=True)

    interview = {
        "interview_id": f"INT-{uuid4().hex[:8].upper()}",
        "candidate_id": f"UPLOAD-{uuid4().hex[:6].upper()}",
        "candidate_name": candidate_name,
        "job_id": "UPLOADED-JD",
        "job_title": job_title,
        "match_score": str(match_score),
        "status": "scheduled",
        "candidate_email": candidate_email,
    }

    path = DATA_DIR / "interviews.csv"
    file_exists = path.exists()

    with open(path, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=interview.keys())

        if not file_exists or path.stat().st_size == 0:
            writer.writeheader()

        writer.writerow(interview)

    return interview