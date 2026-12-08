import os
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse, FileResponse
from sqlalchemy.orm import Session

from router.auth import get_db, get_current_user
from models import CandidateProfile, Skills
from Pydantic.resumePydantic import ParsedResume
from utils.resume_parser import extract_text, parse_resume

router = APIRouter()
db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]

UPLOAD_DIR = "uploads/resumes"
ALLOWED_EXT = {".pdf", ".docx"}
MAX_SIZE = 5 * 1024 * 1024  # 5 MB

os.makedirs(UPLOAD_DIR, exist_ok=True)


def get_candidate(db: Session, user: dict):
    candidate = db.query(CandidateProfile).filter(CandidateProfile.user_id == user.get('id')).first()
    if candidate is None:
        raise HTTPException(status_code=404, detail='Candidate profile not found. Create profile first')
    return candidate


def save_resume_file(file: UploadFile) -> str:
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(status_code=400, detail='Only PDF or DOCX files are allowed')

    content = file.file.read(MAX_SIZE + 1)
    if len(content) > MAX_SIZE:
        raise HTTPException(status_code=413, detail='File too large. Max size is 5 MB')
    if len(content) == 0:
        raise HTTPException(status_code=400, detail='File is empty')

    # File er asol type check (shudhu extension na)
    if ext == ".pdf" and not content.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail='Invalid PDF file')
    if ext == ".docx" and not content.startswith(b"PK"):
        raise HTTPException(status_code=400, detail='Invalid DOCX file')

    # Random naam, jate user er deya naam diye kono attack na hoy
    path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4().hex}{ext}")
    with open(path, "wb") as f:
        f.write(content)
    return path


def remove_file(path: str | None):
    if path and os.path.exists(path):
        os.remove(path)


# 41. Upload Resume
@router.post('/upload-resume')
def upload_resume(user: user_dependency, db: db_dependency, file: UploadFile = File(...)):

    if user is None:
        raise HTTPException(status_code=401, detail='Failed Authentication')

    candidate = get_candidate(db, user)

    if candidate.resume_url:
        raise HTTPException(status_code=400, detail='Resume already uploaded. Use update-resume to replace it')

    candidate.resume_url = save_resume_file(file)

    db.commit()
    return JSONResponse(status_code=201, content={'message': 'Resume uploaded successfully'})


# 42. Download Resume
@router.get('/download-resume')
def download_resume(user: user_dependency, db: db_dependency):

    if user is None:
        raise HTTPException(status_code=401, detail='Failed Authentication')

    candidate = get_candidate(db, user)

    if not candidate.resume_url or not os.path.exists(candidate.resume_url):
        raise HTTPException(status_code=404, detail='Resume not found')

    ext = os.path.splitext(candidate.resume_url)[1]
    download_name = f"{candidate.full_name.replace(' ', '_')}_resume{ext}"

    return FileResponse(path=candidate.resume_url, filename=download_name)


# 43. Update Resume
@router.put('/update-resume')
def update_resume(user: user_dependency, db: db_dependency, file: UploadFile = File(...)):

    if user is None:
        raise HTTPException(status_code=401, detail='Failed Authentication')

    candidate = get_candidate(db, user)

    # Age notun file save koro, tarpor purono ta muche felo
    old_path = candidate.resume_url
    candidate.resume_url = save_resume_file(file)

    db.commit()
    remove_file(old_path)

    return JSONResponse(status_code=200, content={'message': 'Resume updated successfully'})


# 44. Delete Resume
@router.delete('/delete-resume')
def delete_resume(user: user_dependency, db: db_dependency):

    if user is None:
        raise HTTPException(status_code=401, detail='Failed Authentication')

    candidate = get_candidate(db, user)

    if not candidate.resume_url:
        raise HTTPException(status_code=404, detail='Resume not found')

    old_path = candidate.resume_url
    candidate.resume_url = None

    db.commit()
    remove_file(old_path)

    return JSONResponse(status_code=200, content={'message': 'Resume deleted successfully'})


# 45. Resume Parsing
@router.get('/parse-resume', response_model=ParsedResume)
def parse_candidate_resume(user: user_dependency, db: db_dependency):

    if user is None:
        raise HTTPException(status_code=401, detail='Failed Authentication')

    candidate = get_candidate(db, user)

    if not candidate.resume_url or not os.path.exists(candidate.resume_url):
        raise HTTPException(status_code=404, detail='Resume not found')

    text = extract_text(candidate.resume_url)
    if not text.strip():
        raise HTTPException(status_code=422, detail='Could not read text from resume (maybe a scanned PDF)')

    skill_names = [s.name for s in db.query(Skills).all()]

    return parse_resume(text, skill_names)