from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from router.auth import get_db, get_current_user
from models import Applications, Jobs, CompanyMembers, CandidateProfile, Notification, NotificationPreference
from Pydantic.applicationPydantic import ApplicationStatusUpdate

router = APIRouter(tags=["Application"])

db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]

# 129. Application Status Alert
@router.put('/update-application-status/{application_id}')
def update_application_status(
    user: user_dependency,
    db: db_dependency,
    application_id: int,
    data: ApplicationStatusUpdate
):
    if user is None:
        raise HTTPException(status_code=401, detail='Failed Authentication')

    allowed_status = ['reviewed', 'shortlisted', 'interview', 'rejected', 'hired']

    if data.status not in allowed_status:
        raise HTTPException(status_code=400, detail='Invalid application status')

    application = db.query(Applications).filter(
        Applications.id == application_id
    ).first()

    if application is None:
        raise HTTPException(status_code=404, detail='Application not found')

    if user.get('role') != 'admin':
        membership = db.query(CompanyMembers).join(
            Jobs, Jobs.company_id == CompanyMembers.company_id
        ).filter(
            CompanyMembers.user_id == user.get('id'),
            Jobs.id == application.job_id
        ).first()

        if membership is None:
            raise HTTPException(status_code=403, detail='Permission denied')

    application.status = data.status
    db.commit()

    candidate = db.query(CandidateProfile).filter(
        CandidateProfile.id == application.candidate_id
    ).first()

    preference = db.query(NotificationPreference).filter(
        NotificationPreference.user_id == candidate.user_id
    ).first()

    if preference is None or preference.in_app_enabled:
        notification = Notification(
            user_id=candidate.user_id,
            title='Application Status Updated',
            message=f'Your application status has been updated to {data.status}.',
            notification_type='application'
        )
        db.add(notification)
        db.commit()

    return JSONResponse(
        status_code=200,
        content={'message': 'Application status updated and candidate notified'}
    )