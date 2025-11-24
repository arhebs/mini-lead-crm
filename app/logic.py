"""Business logic for selecting an operator for a lead."""

import random
from typing import Optional

from sqlalchemy.orm import Session

from .models import Interaction, Operator, SourceOperatorConfig


def _current_load(db: Session, operator_id: int) -> int:
    """Return count of open interactions assigned to the operator."""

    return (
        db.query(Interaction)
        .filter(Interaction.operator_id == operator_id, Interaction.status == "open")
        .count()
    )


def select_operator(db: Session, source_id: int) -> Optional[Operator]:
    """Select an eligible operator for the given source using weighted random choice.

    Rules:
    - Only active operators with load below their limit are candidates.
    - Weighted selection via random.choices based on SourceOperatorConfig.weight.
    - Returns None if no candidates are available.
    """

    configs = (
        db.query(SourceOperatorConfig)
        .filter(SourceOperatorConfig.source_id == source_id)
        .all()
    )

    candidates = []
    weights = []

    for cfg in configs:
        operator = cfg.operator
        if not operator.active:
            continue

        load = _current_load(db, operator.id)
        if load >= operator.load_limit:
            continue

        candidates.append(operator)
        weights.append(cfg.weight)

    if not candidates:
        return None

    return random.choices(population=candidates, weights=weights)[0]
