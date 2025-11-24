"""Stats router providing aggregated interaction counts."""

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("", response_model=schemas.StatsResponse)
def get_stats(db: Session = Depends(get_db)):
    """Return open and total counts grouped by operator and source."""

    query = (
        db.query(
            models.Interaction.operator_id,
            models.Interaction.source_id,
            func.sum(func.case([(models.Interaction.status == "open", 1)], else_=0)).label(
                "open_count"
            ),
            func.count().label("total_count"),
        )
        .group_by(models.Interaction.operator_id, models.Interaction.source_id)
    )

    items = [
        schemas.StatsItem(
            operator_id=row.operator_id,
            source_id=row.source_id,
            open_count=row.open_count,
            total_count=row.total_count,
        )
        for row in query
    ]

    return schemas.StatsResponse(items=items)
