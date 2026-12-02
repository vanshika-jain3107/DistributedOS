"""Pydantic v2 schemas for Sales Activities."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ActivityCreate(BaseModel):
    """Payload for logging a retailer visit activity."""

    retailer_id: int = Field(..., gt=0)
    visit_date: datetime | None = None
    notes: str = Field(..., min_length=2)
    outcome: str = Field(..., min_length=2, max_length=100)


class ActivityResponse(BaseModel):
    """Sales activity representation."""

    activity_id: int
    salesperson_id: int
    salesperson_name: str | None = None
    retailer_id: int
    retailer_name: str | None = None
    visit_date: datetime
    notes: str
    outcome: str

    model_config = ConfigDict(from_attributes=True)
