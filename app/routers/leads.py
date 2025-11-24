"""Router handling lead registration and interaction management."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import logic, models, schemas
from ..database import get_db

router = APIRouter(prefix="/leads", tags=["leads"])


@router.post("/register", response_model=schemas.LeadRegistrationResponse, status_code=status.HTTP_201_CREATED)
def register_lead(payload: schemas.LeadRegistrationRequest, db: Session = Depends(get_db)):
    """Register a lead, assign an operator if available, and record an interaction."""

    lead = db.query(models.Lead).filter(models.Lead.external_id == payload.external_id).first()
    if not lead:
        lead = models.Lead(external_id=payload.external_id, extra_data=payload.extra_data)
        db.add(lead)
        db.commit()
        db.refresh(lead)

    operator = logic.select_operator(db, payload.source_id)

    interaction = models.Interaction(
        lead_id=lead.id,
        source_id=payload.source_id,
        operator_id=operator.id if operator else None,
        status="open",
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)

    return schemas.LeadRegistrationResponse(interaction=interaction, lead=lead)


@router.get("", response_model=list[schemas.Lead])
def list_leads(db: Session = Depends(get_db)):
    """List leads with their interactions."""

    return db.query(models.Lead).all()


@router.patch("/interactions/{interaction_id}", response_model=schemas.Interaction)
def close_interaction(interaction_id: int, payload: schemas.InteractionUpdate, db: Session = Depends(get_db)):
    """Close an interaction (status -> closed)."""

    interaction = db.query(models.Interaction).filter(models.Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interaction not found")

    interaction.status = payload.status
    db.commit()
    db.refresh(interaction)
    return interaction
