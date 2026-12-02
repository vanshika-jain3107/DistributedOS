"""Sales Activities API router."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.activity import ActivityCreate, ActivityResponse
from app.services import activity_service

router = APIRouter(prefix="/api/activities", tags=["Sales Activities"])


@router.get("", response_model=list[ActivityResponse])
def list_activities(
    retailer_id: int | None = Query(default=None, description="Filter by retailer_id"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ActivityResponse]:
    """List visit activities (Salespersons see only their own visits)."""
    return activity_service.list_activities(db, current_user, retailer_id=retailer_id)


@router.post("", response_model=ActivityResponse, status_code=status.HTTP_201_CREATED)
def create_activity(
    payload: ActivityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ActivityResponse:
    """Log a retailer visit and outcome."""
    return activity_service.create_activity(db, current_user, payload)
