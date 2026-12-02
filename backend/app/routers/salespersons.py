"""Salespersons API router (Admin only)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_admin
from app.models.user import User
from app.schemas.salesperson import SalespersonResponse, SalespersonUpdate
from app.services import salesperson_service

router = APIRouter(prefix="/api/salespersons", tags=["Salespersons"])


@router.get("", response_model=list[SalespersonResponse])
def list_salespersons(
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> list[SalespersonResponse]:
    """List all salesperson accounts and their assigned retailer counts (Admin only)."""
    return salesperson_service.list_salespersons(db)


@router.patch("/{user_id}", response_model=SalespersonResponse)
def update_salesperson(
    user_id: int,
    payload: SalespersonUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> SalespersonResponse:
    """Update salesperson name or active status (Admin only)."""
    return salesperson_service.update_salesperson(db, user_id, payload)
