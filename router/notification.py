
from typing import Annotated
from datetime import timedelta
import os
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel, ConfigDict
from apscheduler.schedulers.background import BackgroundScheduler
from dotenv import load_dotenv
from pywebpush import webpush, WebPushException

from router.auth import get_db, get_current_user
from database import SessionLocal
from models import (
    Notification, Users, PushSubscription, NotificationPreference,
    Interview, Applications, CandidateProfile, Jobs, CompanyMembers
)
from Pydantic.notificationPydantic import (
    NotificationCreate, NotificationResponse, PushSubscriptionCreate,
    InterviewCreate
)
from router.Emailverify import sendEmail


load_dotenv()
router = APIRouter(tags=["Notification"])

db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]

scheduler = BackgroundScheduler()


@router.on_event("startup")
def start_scheduler():
    if not scheduler.running:
        scheduler.start()


# 120. Get Notifications
@router.get('/get-notifications', response_model=list[NotificationResponse])
def get_notifications(user: user_dependency, db: db_dependency):

    if user is None:
        raise HTTPException(status_code=401, detail='Failed Authentication')

    notifications = (
        db.query(Notification)
        .filter(Notification.user_id == user.get('id'))
        .order_by(Notification.created_at.desc())
        .all()
    )

    return notifications


# 121. Mark Notification as Read
@router.put('/mark-notification-read/{notification_id}')
def mark_notification_read(user: user_dependency, db: db_dependency, notification_id: int):

    if user is None:
        raise HTTPException(status_code=401, detail='Failed Authentication')

    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == user.get('id')
    ).first()

    if notification is None:
        raise HTTPException(status_code=404, detail='Notification not found')

    notification.is_read = True
    db.commit()

    return JSONResponse(
        status_code=200,
        content={'message': 'Notification marked as read successfully'}
    )


# 122. Mark All Notifications as Read
@router.put('/mark-all-notifications-read')
def mark_all_notifications_read(user: user_dependency, db: db_dependency):

    if user is None:
        raise HTTPException(status_code=401, detail='Failed Authentication')

    db.query(Notification).filter(
        Notification.user_id == user.get('id'),
        Notification.is_read == False
    ).update(
        {Notification.is_read: True},
        synchronize_session=False
    )

    db.commit()

    return JSONResponse(
        status_code=200,
        content={'message': 'All notifications marked as read successfully'}
    )


# 123. Delete Notification
@router.delete('/delete-notification/{notification_id}')
def delete_notification(user: user_dependency, db: db_dependency, notification_id: int):

    if user is None:
        raise HTTPException(status_code=401, detail='Failed Authentication')

    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == user.get('id')
    ).first()

    if notification is None:
        raise HTTPException(status_code=404, detail='Notification not found')

    db.delete(notification)
    db.commit()

    return JSONResponse(
        status_code=200,
        content={'message': 'Notification deleted successfully'}
    )


# 124. Email Notifications
@router.post('/send-email-notification/{notification_id}')
def send_email_notification(user: user_dependency, db: db_dependency, notification_id: int):

    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == user.get('id')
    ).first()

    if notification is None:
        raise HTTPException(status_code=404, detail='Notification not found')

    preference = db.query(NotificationPreference).filter(
        NotificationPreference.user_id == user.get('id')
    ).first()

    if preference and not preference.email_enabled:
        raise HTTPException(status_code=400, detail='Email notifications are disabled')

    current_user = db.query(Users).filter(
        Users.id == user.get('id')
    ).first()

    if current_user is None or not current_user.email:
        raise HTTPException(status_code=404, detail='User email not found')

    email_sent = sendEmail(
        subject=notification.title,
        content=notification.message,
        to_address=current_user.email
    )

    if not email_sent:
        raise HTTPException(status_code=500, detail='Email sending failed')

    return JSONResponse(
        status_code=200,
        content={'message': 'Email notification sent successfully'}
    )


# 125. In-App Notifications
@router.post('/create-notification', response_model=NotificationResponse)
def create_notification(user: user_dependency, db: db_dependency, data: NotificationCreate):

    preference = db.query(NotificationPreference).filter(
        NotificationPreference.user_id == user.get('id')
    ).first()

    if preference and not preference.in_app_enabled:
        raise HTTPException(status_code=400, detail='In-app notifications are disabled')

    notification = Notification(
        user_id=user.get('id'),
        title=data.title,
        message=data.message,
        notification_type=data.notification_type
    )

    db.add(notification)
    db.commit()
    db.refresh(notification)

    return notification


# 126. Save Push Subscription
@router.post('/push-subscription')
def save_push_subscription(
    user: user_dependency,
    db: db_dependency,
    data: PushSubscriptionCreate
):

    if user is None:
        raise HTTPException(status_code=401, detail='Failed Authentication')

    subscription = db.query(PushSubscription).filter(
        PushSubscription.user_id == user.get('id')
    ).first()

    if subscription:
        subscription.endpoint = data.endpoint
        subscription.p256dh = data.p256dh
        subscription.auth = data.auth
    else:
        subscription = PushSubscription(
            user_id=user.get('id'),
            endpoint=data.endpoint,
            p256dh=data.p256dh,
            auth=data.auth
        )
        db.add(subscription)

    db.commit()

    return JSONResponse(
        status_code=200,
        content={'message': 'Push subscription saved successfully'}
    )


# 126. Send Push Notification
@router.post('/send-push-notification/{notification_id}')
def send_push_notification(user: user_dependency, db: db_dependency, notification_id: int):

    if user is None:
        raise HTTPException(status_code=401, detail='Failed Authentication')

    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == user.get('id')
    ).first()

    if notification is None:
        raise HTTPException(status_code=404, detail='Notification not found')

    subscriptions = db.query(PushSubscription).filter(
        PushSubscription.user_id == user.get('id')
    ).all()

    if not subscriptions:
        raise HTTPException(status_code=404, detail='Push subscription not found')

    sent_count = 0

    for subscription in subscriptions:
        try:
            webpush(
                subscription_info={
                    "endpoint": subscription.endpoint,
                    "keys": {
                        "p256dh": subscription.p256dh,
                        "auth": subscription.auth
                    }
                },
                data=json.dumps({
                    "title": notification.title,
                    "message": notification.message
                }),
                vapid_private_key=os.getenv("VAPID_PRIVATE_KEY_PATH"),
                vapid_claims={
                    "sub": f"mailto:{os.getenv('EMAIL_ADDRESS')}"
                }
            )
            sent_count += 1

        except WebPushException:
            continue

    if sent_count == 0:
        raise HTTPException(status_code=500, detail='Push notification sending failed')

    return JSONResponse(
        status_code=200,
        content={'message': f'Push notification sent to {sent_count} device(s)'}
    )


# 127. Notification Preferences
class NotificationPreferenceSchema(BaseModel):
    email_enabled: bool = True
    in_app_enabled: bool = True
    push_enabled: bool = True


class NotificationPreferenceResponse(NotificationPreferenceSchema):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int


@router.get('/notification-preferences', response_model=NotificationPreferenceResponse)
def get_notification_preferences(user: user_dependency, db: db_dependency):

    preference = db.query(NotificationPreference).filter(
        NotificationPreference.user_id == user.get('id')
    ).first()

    if preference is None:
        preference = NotificationPreference(user_id=user.get('id'))
        db.add(preference)
        db.commit()
        db.refresh(preference)

    return preference


@router.put('/notification-preferences', response_model=NotificationPreferenceResponse)
def update_notification_preferences(
    user: user_dependency,
    db: db_dependency,
    data: NotificationPreferenceSchema
):

    preference = db.query(NotificationPreference).filter(
        NotificationPreference.user_id == user.get('id')
    ).first()

    if preference is None:
        preference = NotificationPreference(user_id=user.get('id'))

    preference.email_enabled = data.email_enabled
    preference.in_app_enabled = data.in_app_enabled
    preference.push_enabled = data.push_enabled

    db.add(preference)
    db.commit()
    db.refresh(preference)

    return preference


# 128. Interview Reminder
def send_interview_reminder(interview_id: int):

    db = SessionLocal()

    try:
        interview = db.query(Interview).filter(
            Interview.id == interview_id
        ).first()

        if interview is None:
            return

        application = db.query(Applications).filter(
            Applications.id == interview.application_id
        ).first()

        if application is None:
            return

        candidate = db.query(CandidateProfile).filter(
            CandidateProfile.id == application.candidate_id
        ).first()

        if candidate is None:
            return

        preference = db.query(NotificationPreference).filter(
            NotificationPreference.user_id == candidate.user_id
        ).first()

        if preference is None or preference.in_app_enabled:
            notification = Notification(
                user_id=candidate.user_id,
                title='Interview Reminder',
                message=f'Your interview is scheduled at {interview.scheduled_at}.',
                notification_type='interview'
            )

            db.add(notification)
            db.commit()

    finally:
        db.close()


# 128. Create Interview
@router.post('/create-interview')
def create_interview(user: user_dependency, db: db_dependency, data: InterviewCreate):

    if user is None:
        raise HTTPException(status_code=401, detail='Failed Authentication')

    application = db.query(Applications).filter(
        Applications.id == data.application_id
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

    candidate = db.query(CandidateProfile).filter(
        CandidateProfile.id == application.candidate_id
    ).first()

    if candidate is None:
        raise HTTPException(status_code=404, detail='Candidate not found')

    interview = Interview(
        application_id=data.application_id,
        scheduled_at=data.scheduled_at,
        location=data.location,
        meeting_link=data.meeting_link
    )

    db.add(interview)
    db.commit()
    db.refresh(interview)

    scheduler.add_job(
        send_interview_reminder,
        'date',
        run_date=interview.scheduled_at - timedelta(minutes=30),
        args=[interview.id],
        id=f'interview_{interview.id}',
        replace_existing=True
    )

    preference = db.query(NotificationPreference).filter(
        NotificationPreference.user_id == candidate.user_id
    ).first()

    if preference is None or preference.in_app_enabled:
        notification = Notification(
            user_id=candidate.user_id,
            title='Interview Scheduled',
            message=f'Your interview is scheduled at {data.scheduled_at}.',
            notification_type='interview'
        )

        db.add(notification)
        db.commit()

    return JSONResponse(
        status_code=201,
        content={'message': 'Interview created successfully'}
    )
