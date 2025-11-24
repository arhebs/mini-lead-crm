"""SQLAlchemy models for the MiniCRM domain entities."""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    JSON,
)
from sqlalchemy.orm import relationship

from .database import Base


class Operator(Base):
    __tablename__ = "operators"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    active = Column(Boolean, default=True, nullable=False)
    load_limit = Column(Integer, default=10, nullable=False)

    configs = relationship(
        "SourceOperatorConfig", back_populates="operator", cascade="all, delete"
    )
    interactions = relationship("Interaction", back_populates="operator")


class Source(Base):
    __tablename__ = "sources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)

    configs = relationship(
        "SourceOperatorConfig", back_populates="source", cascade="all, delete"
    )
    interactions = relationship("Interaction", back_populates="source")


class SourceOperatorConfig(Base):
    __tablename__ = "source_operator_configs"

    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, ForeignKey("sources.id", ondelete="CASCADE"), nullable=False)
    operator_id = Column(
        Integer, ForeignKey("operators.id", ondelete="CASCADE"), nullable=False
    )
    weight = Column(Integer, default=100, nullable=False)

    source = relationship("Source", back_populates="configs")
    operator = relationship("Operator", back_populates="configs")

    __table_args__ = (
        UniqueConstraint("source_id", "operator_id", name="uix_source_operator"),
        CheckConstraint("weight > 0", name="chk_weight_positive"),
        Index("idx_config_source", "source_id"),
    )


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    external_id = Column(String, unique=True, nullable=False, index=True)
    extra_data = Column(JSON, nullable=True)

    interactions = relationship(
        "Interaction", back_populates="lead", cascade="all, delete-orphan"
    )


class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id", ondelete="CASCADE"), nullable=False)
    source_id = Column(Integer, ForeignKey("sources.id"), nullable=False)
    operator_id = Column(Integer, ForeignKey("operators.id"), nullable=True)
    status = Column(
        Enum("open", "closed", name="interaction_status"), default="open", nullable=False
    )
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )

    lead = relationship("Lead", back_populates="interactions")
    source = relationship("Source", back_populates="interactions")
    operator = relationship("Operator", back_populates="interactions")

    __table_args__ = (
        Index("idx_interaction_operator_status", "operator_id", "status"),
        Index("idx_interaction_lead", "lead_id"),
    )
