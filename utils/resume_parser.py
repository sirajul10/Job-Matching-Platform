import os
import re

from pypdf import PdfReader
from docx import Document

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(\+?\d[\d\s\-().]{8,}\d)")


def extract_text(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()

    if ext == ".pdf":
        reader = PdfReader(path)
        return "\n".join((page.extract_text() or "") for page in reader.pages)

    if ext == ".docx":
        doc = Document(path)
        return "\n".join(p.text for p in doc.paragraphs)

    return ""


def parse_resume(text: str, skill_names: list[str]) -> dict:
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    email_match = EMAIL_RE.search(text)
    phone_match = PHONE_RE.search(text)

    # Resume er prothom line shadharonoto naam hoy (guess)
    full_name = lines[0] if lines and len(lines[0]) <= 60 else None

    # Skills table er naam gulo resume text e khuje dekhbe
    found_skills = []
    for name in skill_names:
        pattern = r"(?<!\w)" + re.escape(name) + r"(?!\w)"
        if re.search(pattern, text, re.IGNORECASE):
            found_skills.append(name)

    return {
        "full_name": full_name,
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0).strip() if phone_match else None,
        "skills": found_skills,
    }