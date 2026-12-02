"""Retailers API router."""

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_admin, get_current_user
from app.models.user import User
from app.schemas.retailer import RetailerCreate, RetailerResponse, RetailerUpdate
from app.services import retailer_service

router = APIRouter(prefix="/api/retailers", tags=["Retailers"])


@router.get("", response_model=list[RetailerResponse])
def list_retailers(
    search: str | None = Query(default=None, description="Filter by business name, contact, or phone"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[RetailerResponse]:
    """List retailers (Admin sees all; Salesperson sees assigned retailers only)."""
    return retailer_service.list_retailers(db, current_user, search=search)


@router.get("/{retailer_id}", response_model=RetailerResponse)
def get_retailer(
    retailer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RetailerResponse:
    """Get a single retailer (Salesperson restricted to assigned retailers)."""
    return retailer_service.get_retailer(db, retailer_id, current_user)


@router.post("", response_model=RetailerResponse, status_code=status.HTTP_201_CREATED)
def create_retailer(
    payload: RetailerCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> RetailerResponse:
    """Create a retailer (Admin only)."""
    return retailer_service.create_retailer(db, payload)


@router.patch("/{retailer_id}", response_model=RetailerResponse)
def update_retailer(
    retailer_id: int,
    payload: RetailerUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> RetailerResponse:
    """Update a retailer including credit_limit (Admin only)."""
    return retailer_service.update_retailer(db, retailer_id, payload)


@router.delete("/{retailer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_retailer(
    retailer_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> Response:
    """Delete a retailer (Admin only)."""
    retailer_service.delete_retailer(db, retailer_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
