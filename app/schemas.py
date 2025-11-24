"""Pydantic schemas for request/response payloads."""

from datetime import datetime
from typing import Any, List, Optional, Literal

from pydantic import BaseModel, Field, field_validator


# -----------------
# Base DTOs
# -----------------


class OperatorBase(BaseModel):
    """Shared fields for operator DTOs."""

    name: str
    active: bool = True
    load_limit: int = 10


class OperatorCreate(OperatorBase):
    pass


class OperatorUpdate(BaseModel):
    """Partial update payload for an operator."""

    active: Optional[bool] = None
    load_limit: Optional[int] = None


class Operator(OperatorBase):
    id: int

    class Config:
        """Enable ORM mode for SQLAlchemy model compatibility."""
        orm_mode = True


class SourceBase(BaseModel):
    """Shared fields for source DTOs."""

    name: str


class SourceCreate(SourceBase):
    pass


class SourceUpdate(BaseModel):
    """Partial update payload for a source."""

    name: Optional[str] = None


class Source(SourceBase):
    id: int

    class Config:
        """Enable ORM mode for SQLAlchemy model compatibility."""
        orm_mode = True


class SourceOperatorConfigBase(BaseModel):
    """Base config linking a source to an operator with a weight."""

    source_id: int
    operator_id: int
    weight: int = Field(default=100, gt=0)

    @field_validator("weight")
    @classmethod
    def weight_positive(cls, value: int) -> int:
        """Ensure weight is strictly positive."""
        if value <= 0:
            raise ValueError("weight must be greater than 0")
        return value


class SourceOperatorConfigCreate(SourceOperatorConfigBase):
    pass


class SourceOperatorConfigUpdate(BaseModel):
    """Partial update for config weight."""

    weight: Optional[int] = Field(default=None, gt=0)

    @field_validator("weight")
    @classmethod
    def weight_positive_optional(cls, value: Optional[int]) -> Optional[int]:
        """Validate optional weight when present."""
        if value is not None and value <= 0:
            raise ValueError("weight must be greater than 0")
        return value


class SourceOperatorConfig(SourceOperatorConfigBase):
    id: int

    class Config:
        """Enable ORM mode for SQLAlchemy model compatibility."""
        orm_mode = True


class InteractionCreate(BaseModel):
    """Payload used internally when creating an interaction."""

    lead_id: int
    source_id: int
    operator_id: Optional[int]
    status: Literal["open", "closed"] = "open"


class Interaction(BaseModel):
    """Interaction data returned in responses."""

    id: int
    lead_id: int
    source_id: int
    operator_id: Optional[int]
    status: Literal["open", "closed"]
    created_at: datetime

    class Config:
        """Enable ORM mode for SQLAlchemy model compatibility."""
        orm_mode = True


class LeadBase(BaseModel):
    """Shared fields for lead DTOs."""

    external_id: str
    extra_data: Optional[Any] = None


class LeadCreate(LeadBase):
    """Payload used when creating a lead alongside registration."""

    source_id: int


class Lead(LeadBase):
    """Lead with nested interactions for listing endpoints."""

    id: int
    interactions: List[Interaction] = Field(default_factory=list)

    class Config:
        """Enable ORM mode for SQLAlchemy model compatibility."""
        orm_mode = True


class LeadRegistrationRequest(BaseModel):
    """Incoming payload for POST /leads/register."""

    external_id: str
    source_id: int
    extra_data: Optional[Any] = None


class LeadRegistrationResponse(BaseModel):
    """Response payload combining the lead and created interaction."""

    interaction: Interaction
    lead: Lead


class InteractionUpdate(BaseModel):
    """Payload to close an interaction."""

    status: Literal["closed"]


class StatsItem(BaseModel):
    """Aggregated counts per operator/source pair."""

    operator_id: Optional[int]
    source_id: int
    open_count: int
    total_count: int


class StatsResponse(BaseModel):
    """Wrapper for stats endpoint response."""

    items: List[StatsItem]
