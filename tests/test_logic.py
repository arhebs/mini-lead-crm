"""Unit tests for routing logic (select_operator)."""

from datetime import datetime, timezone
import random

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app import logic, models
from app.database import Base


def setup_in_memory_db():
    """Create a fresh in-memory SQLite DB and session factory for tests."""

    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return engine, TestingSessionLocal


def create_operator(db: Session, name: str, active: bool = True, load_limit: int = 10):
    """Helper to create an operator."""

    op = models.Operator(name=name, active=active, load_limit=load_limit)
    db.add(op)
    db.commit()
    db.refresh(op)
    return op


def create_config(db: Session, source_id: int, operator_id: int, weight: int = 100):
    """Helper to create a source-operator config."""

    cfg = models.SourceOperatorConfig(source_id=source_id, operator_id=operator_id, weight=weight)
    db.add(cfg)
    db.commit()
    db.refresh(cfg)
    return cfg


def create_interaction(db: Session, lead_id: int, source_id: int, operator_id: int | None, status: str = "open"):
    """Helper to create an interaction for load setup."""

    interaction = models.Interaction(
        lead_id=lead_id,
        source_id=source_id,
        operator_id=operator_id,
        status=status,
        created_at=datetime.now(timezone.utc),
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


def test_weighted_selection_uses_weights(monkeypatch):
    """random.choices receives configured weights and returns weighted pick."""

    engine, SessionLocal = setup_in_memory_db()
    db = SessionLocal()

    source = models.Source(name="src")
    db.add(source)
    db.commit()
    db.refresh(source)

    op1 = create_operator(db, "op1")
    op2 = create_operator(db, "op2")
    op3 = create_operator(db, "op3")

    create_config(db, source.id, op1.id, weight=10)
    create_config(db, source.id, op2.id, weight=20)
    create_config(db, source.id, op3.id, weight=70)

    captured = {}

    def fake_choices(population, weights, k=1):
        """Capture inputs and return last population item deterministically."""
        captured["population"] = population
        captured["weights"] = weights
        return [population[-1]]  # return op3 deterministically

    monkeypatch.setattr(random, "choices", fake_choices)

    selected = logic.select_operator(db, source.id)

    assert captured["weights"] == [10, 20, 70]
    assert selected == op3

    db.close()
    engine.dispose()


def test_load_limit_excludes_full_operator():
    """Operators at capacity are excluded; available operator is chosen."""

    engine, SessionLocal = setup_in_memory_db()
    db = SessionLocal()

    source = models.Source(name="src")
    db.add(source)
    db.commit()
    db.refresh(source)

    op_full = create_operator(db, "full", load_limit=1)
    op_free = create_operator(db, "free", load_limit=5)

    create_config(db, source.id, op_full.id, weight=50)
    create_config(db, source.id, op_free.id, weight=50)

    lead = models.Lead(external_id="L1")
    db.add(lead)
    db.commit()
    db.refresh(lead)

    # fill op_full to capacity
    create_interaction(db, lead.id, source.id, op_full.id)

    selected = logic.select_operator(db, source.id)

    assert selected == op_free

    db.close()
    engine.dispose()


def test_inactive_operator_excluded_and_fallback_none():
    """Inactive operator is filtered out; with no others, returns None."""

    engine, SessionLocal = setup_in_memory_db()
    db = SessionLocal()

    source = models.Source(name="src")
    db.add(source)
    db.commit()
    db.refresh(source)

    op_inactive = create_operator(db, "inactive", active=False)
    create_config(db, source.id, op_inactive.id)

    selected = logic.select_operator(db, source.id)
    assert selected is None

    db.close()
    engine.dispose()


def test_no_configs_returns_none():
    """No configs -> no candidates -> None."""

    engine, SessionLocal = setup_in_memory_db()
    db = SessionLocal()

    selected = logic.select_operator(db, source_id=999)
    assert selected is None

    db.close()
    engine.dispose()
