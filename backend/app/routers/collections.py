"""Collections & Overdue Aging API router."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.billing import OverdueCollectionsResponse
from app.services import billing_service

router = APIRouter(prefix="/api/collections", tags=["Collections"])


@router.get("/overdue", response_model=OverdueCollectionsResponse)
def get_overdue_collections(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> OverdueCollectionsResponse:
    """Return overdue invoices grouped into 0-30, 31-60, 61-90, and 90+ day aging buckets."""
    return billing_service.get_overdue_collections(db, current_user)
