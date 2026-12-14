from pydantic import BaseModel, ConfigDict, Field
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import StudentProfile, User
from app.schemas import ProfileRead, ProfileUpdate

router = APIRouter(prefix="/users", tags=["student profile"])


@router.get("/me/profile", response_model=ProfileRead)
def read_profile(user: User = Depends(get_current_user)):
    return user.profile


@router.put("/me/profile", response_model=ProfileRead)
def update_profile(payload: ProfileUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = user.profile
    if profile is None:
        profile = StudentProfile(user_id=user.id)
        db.add(profile)
    profile.display_name = payload.display_name.strip()
    profile.learning_goal = payload.learning_goal.strip()
    profile.timezone = payload.timezone.strip()
    db.commit()
    db.refresh(profile)
    return profile


class StudyPreferencesUpdate(BaseModel):
    daily_goal_actions: int = Field(default=3, ge=1, le=20)
    reminder_enabled: bool = False
    reminder_time: str = Field(default="18:00", pattern=r"^(?:[01]\\d|2[0-3]):[0-5]\\d$")


class StudyPreferencesRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    daily_goal_actions: int
    reminder_enabled: bool
    reminder_time: str


@router.get("/me/study-preferences", response_model=StudyPreferencesRead)
def read_study_preferences(user: User = Depends(get_current_user)):
    return user.profile


@router.put("/me/study-preferences", response_model=StudyPreferencesRead)
def update_study_preferences(payload: StudyPreferencesUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = user.profile
    if profile is None:
        profile = StudentProfile(user_id=user.id)
        db.add(profile)
    profile.daily_goal_actions = payload.daily_goal_actions
    profile.reminder_enabled = payload.reminder_enabled
    profile.reminder_time = payload.reminder_time
    db.commit()
    db.refresh(profile)
    return profile
