"""Business logic for Retailers with RBAC filtering."""

from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.models.retailer import Retailer
from app.models.user import User, UserRole
from app.schemas.retailer import RetailerCreate, RetailerResponse, RetailerUpdate


def _to_response(retailer: Retailer) -> RetailerResponse:
    salesperson_name = (
        retailer.assigned_salesperson.name if retailer.assigned_salesperson else None
    )
    return RetailerResponse(
        retailer_id=retailer.retailer_id,
        business_name=retailer.business_name,
        contact_person=retailer.contact_person,
        phone=retailer.phone,
        address=retailer.address,
        assigned_salesperson_id=retailer.assigned_salesperson_id,
        assigned_salesperson_name=salesperson_name,
        credit_limit=retailer.credit_limit,
        current_balance=retailer.current_balance,
    )


def _validate_salesperson_id(db: Session, salesperson_id: int | None) -> None:
    if salesperson_id is None:
        return
    user = db.query(User).filter(User.user_id == salesperson_id).first()
    if user is None or user.role != UserRole.SALESPERSON:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="assigned_salesperson_id must reference an existing SALESPERSON user.",
        )


def list_retailers(
    db: Session,
    current_user: User,
    search: str | None = None,
) -> list[RetailerResponse]:
    """Return all retailers for Admin, or only assigned retailers for Salesperson."""
    query = db.query(Retailer).options(joinedload(Retailer.assigned_salesperson))

    if current_user.role == UserRole.SALESPERSON:
        query = query.filter(Retailer.assigned_salesperson_id == current_user.user_id)

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Retailer.business_name.ilike(pattern),
                Retailer.contact_person.ilike(pattern),
                Retailer.phone.ilike(pattern),
            )
        )

    retailers = query.order_by(Retailer.retailer_id.desc()).all()
    return [_to_response(item) for item in retailers]


def get_retailer(db: Session, retailer_id: int, current_user: User) -> RetailerResponse:
    """Fetch a single retailer, enforcing Salesperson assignment ownership."""
    retailer = (
        db.query(Retailer)
        .options(joinedload(Retailer.assigned_salesperson))
        .filter(Retailer.retailer_id == retailer_id)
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
            detail="You do not have access to this retailer.",
        )

    return _to_response(retailer)


def create_retailer(db: Session, payload: RetailerCreate) -> RetailerResponse:
    """Create a new retailer (Admin only)."""
    _validate_salesperson_id(db, payload.assigned_salesperson_id)

    retailer = Retailer(
        business_name=payload.business_name.strip(),
        contact_person=payload.contact_person.strip(),
        phone=payload.phone.strip(),
        address=payload.address.strip(),
        assigned_salesperson_id=payload.assigned_salesperson_id,
        credit_limit=payload.credit_limit,
        current_balance=Decimal("0.00"),
    )
    db.add(retailer)
    db.commit()
    db.refresh(retailer)
    return _to_response(retailer)


def update_retailer(
    db: Session,
    retailer_id: int,
    payload: RetailerUpdate,
) -> RetailerResponse:
    """Update retailer fields including credit_limit (Admin only)."""
    retailer = (
        db.query(Retailer)
        .options(joinedload(Retailer.assigned_salesperson))
        .filter(Retailer.retailer_id == retailer_id)
        .first()
    )
    if retailer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Retailer not found.",
        )

    updates = payload.model_dump(exclude_unset=True)
    if "assigned_salesperson_id" in updates:
        _validate_salesperson_id(db, updates["assigned_salesperson_id"])

    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(retailer, field, value)

    db.commit()
    db.refresh(retailer)
    return _to_response(retailer)


def delete_retailer(db: Session, retailer_id: int) -> None:
    """Delete a retailer if no dependent orders or invoices block it (Admin only)."""
    retailer = db.query(Retailer).filter(Retailer.retailer_id == retailer_id).first()
    if retailer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Retailer not found.",
        )
    try:
        db.delete(retailer)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete retailer with existing orders, invoices, or activities.",
        ) from exc
