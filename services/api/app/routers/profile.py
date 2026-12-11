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
