"""Pydantic schemas for request/response payloads."""

from datetime import datetime
from typing import Any, List, Optional, Literal

from pydantic import BaseModel, Field, field_validator, ConfigDict


# -----------------
# Base DTOs
# -----------------


class OperatorBase(BaseModel):
    """Shared fields for operator DTOs."""

    name: str
    active: bool = True
    load_limit: int = Field(default=10, ge=0)


class OperatorCreate(OperatorBase):
    pass


class OperatorUpdate(BaseModel):
    """Partial update payload for an operator."""

    active: Optional[bool] = None
    load_limit: Optional[int] = Field(default=None, ge=0)


class Operator(OperatorBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class SourceBase(BaseModel):
    """Shared fields for source DTOs."""

    name: str = Field(..., min_length=1, max_length=255)


class SourceCreate(SourceBase):
    pass


class SourceUpdate(BaseModel):
    """Partial update payload for a source."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=255)


class Source(SourceBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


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

    model_config = ConfigDict(from_attributes=True)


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

    model_config = ConfigDict(from_attributes=True)


class LeadBase(BaseModel):
    """Shared fields for lead DTOs."""

    external_id: str = Field(..., min_length=1, max_length=255)
    extra_data: Optional[Any] = None


class LeadCreate(LeadBase):
    """Payload used when creating a lead alongside registration."""

    source_id: int


class Lead(LeadBase):
    """Lead with nested interactions for listing endpoints."""

    id: int
    interactions: List[Interaction] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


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
