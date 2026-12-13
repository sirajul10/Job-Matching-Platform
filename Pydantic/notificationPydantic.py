from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class NotificationCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    message: str
    notification_type: Optional[str] = Field(default=None, max_length=50)


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    message: str
    notification_type: Optional[str] = None
    is_read: bool
    created_at: datetime
class PushSubscriptionCreate(BaseModel):
    endpoint: str
    p256dh: str
    auth: str
# Interview Schemas

class InterviewCreate(BaseModel):
    application_id: int
    scheduled_at: datetime
    location: Optional[str] = None
    meeting_link: Optional[str] = None

class InterviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_id: int
    scheduled_at: datetime
    location: Optional[str] = None
    meeting_link: Optional[str] = None
    status: str
    created_at: datetime