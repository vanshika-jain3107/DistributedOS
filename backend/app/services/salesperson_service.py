"""Business logic for Salesperson management (Admin only)."""

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.retailer import Retailer
from app.models.user import User, UserRole
from app.schemas.salesperson import SalespersonResponse, SalespersonUpdate


def list_salespersons(db: Session) -> list[SalespersonResponse]:
    """List all SALESPERSON users with their assigned retailer counts."""
    rows = (
        db.query(User, func.count(Retailer.retailer_id).label("retailer_count"))
        .outerjoin(Retailer, Retailer.assigned_salesperson_id == User.user_id)
        .filter(User.role == UserRole.SALESPERSON)
        .group_by(User.user_id)
        .order_by(User.user_id.asc())
        .all()
    )

    return [
        SalespersonResponse(
            user_id=user.user_id,
            name=user.name,
            email=user.email,
            role=user.role,
            is_active=user.is_active,
            created_at=user.created_at,
            assigned_retailer_count=count,
        )
        for user, count in rows
    ]


def update_salesperson(
    db: Session,
    user_id: int,
    payload: SalespersonUpdate,
) -> SalespersonResponse:
    """Update a salesperson's name or active status (Admin only)."""
    user = (
        db.query(User)
        .filter(User.user_id == user_id, User.role == UserRole.SALESPERSON)
        .first()
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Salesperson not found.",
        )

    updates = payload.model_dump(exclude_unset=True)
    if "name" in updates and updates["name"] is not None:
        user.name = updates["name"].strip()
    if "is_active" in updates and updates["is_active"] is not None:
        user.is_active = updates["is_active"]

    db.commit()
    db.refresh(user)

    retailer_count = (
        db.query(func.count(Retailer.retailer_id))
        .filter(Retailer.assigned_salesperson_id == user.user_id)
        .scalar()
        or 0
    )

    return SalespersonResponse(
        user_id=user.user_id,
        name=user.name,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
        assigned_retailer_count=retailer_count,
    )
