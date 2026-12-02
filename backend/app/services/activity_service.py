"""Business logic for Salesperson Visit Activities."""

from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models.retailer import Retailer
from app.models.sales_activity import SalesActivity
from app.models.user import User, UserRole
from app.schemas.activity import ActivityCreate, ActivityResponse


def _to_response(activity: SalesActivity) -> ActivityResponse:
    return ActivityResponse(
        activity_id=activity.activity_id,
        salesperson_id=activity.salesperson_id,
        salesperson_name=activity.salesperson.name if activity.salesperson else None,
        retailer_id=activity.retailer_id,
        retailer_name=activity.retailer.business_name if activity.retailer else None,
        visit_date=activity.visit_date,
        notes=activity.notes,
        outcome=activity.outcome,
    )


def list_activities(
    db: Session,
    current_user: User,
    retailer_id: int | None = None,
) -> list[ActivityResponse]:
    """List visit activities; Salespersons only see their own logged visits."""
    query = db.query(SalesActivity).options(
        joinedload(SalesActivity.salesperson),
        joinedload(SalesActivity.retailer),
    )

    if current_user.role == UserRole.SALESPERSON:
        query = query.filter(SalesActivity.salesperson_id == current_user.user_id)

    if retailer_id is not None:
        query = query.filter(SalesActivity.retailer_id == retailer_id)

    activities = query.order_by(SalesActivity.visit_date.desc()).all()
    return [_to_response(item) for item in activities]


def create_activity(
    db: Session,
    current_user: User,
    payload: ActivityCreate,
) -> ActivityResponse:
    """Log a visit activity; Salespersons may only log visits for assigned retailers."""
    retailer = (
        db.query(Retailer)
        .filter(Retailer.retailer_id == payload.retailer_id)
        .first()
    )
    if retailer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Retailer not found.",
        )

    if (
        current_user.role == UserRole.SALESPERSON
        and retailer.assigned_salesperson_id != current_user.user_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only log visit activities for your assigned retailers.",
        )

    activity = SalesActivity(
        salesperson_id=current_user.user_id,
        retailer_id=payload.retailer_id,
        visit_date=payload.visit_date or datetime.now(UTC),
        notes=payload.notes.strip(),
        outcome=payload.outcome.strip(),
    )
    db.add(activity)
    db.commit()
    db.refresh(activity)

    loaded = (
        db.query(SalesActivity)
        .options(
            joinedload(SalesActivity.salesperson),
            joinedload(SalesActivity.retailer),
        )
        .filter(SalesActivity.activity_id == activity.activity_id)
        .first()
    )
    return _to_response(loaded or activity)
