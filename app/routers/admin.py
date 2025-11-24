"""Admin router for operators, sources, and configs."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/admin", tags=["admin"])


# Operators


@router.post("/operators", response_model=schemas.Operator, status_code=status.HTTP_201_CREATED)
def create_operator(operator: schemas.OperatorCreate, db: Session = Depends(get_db)):
    """Create a new operator."""

    db_operator = models.Operator(**operator.model_dump())
    db.add(db_operator)
    db.commit()
    db.refresh(db_operator)
    return db_operator


@router.get("/operators", response_model=list[schemas.Operator])
def list_operators(db: Session = Depends(get_db)):
    """List all operators."""

    return db.query(models.Operator).all()


@router.patch("/operators/{operator_id}", response_model=schemas.Operator)
def update_operator(operator_id: int, payload: schemas.OperatorUpdate, db: Session = Depends(get_db)):
    """Update operator active flag or load limit."""

    db_operator = db.query(models.Operator).filter(models.Operator.id == operator_id).first()
    if not db_operator:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Operator not found")

    if payload.active is not None:
        db_operator.active = payload.active
    if payload.load_limit is not None:
        db_operator.load_limit = payload.load_limit

    db.commit()
    db.refresh(db_operator)
    return db_operator


# Sources


@router.post("/sources", response_model=schemas.Source, status_code=status.HTTP_201_CREATED)
def create_source(source: schemas.SourceCreate, db: Session = Depends(get_db)):
    """Create a new source."""

    db_source = models.Source(**source.model_dump())
    db.add(db_source)
    db.commit()
    db.refresh(db_source)
    return db_source


@router.patch("/sources/{source_id}", response_model=schemas.Source)
def update_source(source_id: int, payload: schemas.SourceUpdate, db: Session = Depends(get_db)):
    """Update source name."""

    db_source = db.query(models.Source).filter(models.Source.id == source_id).first()
    if not db_source:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")

    if payload.name is not None:
        db_source.name = payload.name

    db.commit()
    db.refresh(db_source)
    return db_source


@router.delete("/sources/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_source(source_id: int, db: Session = Depends(get_db)):
    """Delete a source and cascade configs/interactions via FK."""

    db_source = db.query(models.Source).filter(models.Source.id == source_id).first()
    if not db_source:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")

    db.delete(db_source)
    db.commit()
    return None


# Configs


@router.post("/config", response_model=schemas.SourceOperatorConfig, status_code=status.HTTP_201_CREATED)
def create_config(cfg: schemas.SourceOperatorConfigCreate, db: Session = Depends(get_db)):
    """Create a weighted link between source and operator."""

    db_cfg = models.SourceOperatorConfig(**cfg.model_dump())
    db.add(db_cfg)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(db_cfg)
    return db_cfg


@router.patch("/config/{config_id}", response_model=schemas.SourceOperatorConfig)
def update_config(config_id: int, payload: schemas.SourceOperatorConfigUpdate, db: Session = Depends(get_db)):
    """Update config weight."""

    db_cfg = db.query(models.SourceOperatorConfig).filter(models.SourceOperatorConfig.id == config_id).first()
    if not db_cfg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Config not found")

    if payload.weight is not None:
        db_cfg.weight = payload.weight

    db.commit()
    db.refresh(db_cfg)
    return db_cfg


@router.delete("/config/{config_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_config(config_id: int, db: Session = Depends(get_db)):
    """Delete a config link."""

    db_cfg = db.query(models.SourceOperatorConfig).filter(models.SourceOperatorConfig.id == config_id).first()
    if not db_cfg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Config not found")

    db.delete(db_cfg)
    db.commit()
    return None
