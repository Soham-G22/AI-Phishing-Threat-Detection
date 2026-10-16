
"""Enforce the 0-1 risk score range.

Revision ID: 9f31c2a64e70
Revises: 7e76402dc662
"""

from typing import Sequence, Union

from alembic import op


revision: str = "9f31c2a64e70"
down_revision: Union[str, Sequence[str], None] = "7e76402dc662"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_detection_events_risk_score_0_1",
        "detection_events",
        "risk_score >= 0 AND risk_score <= 1",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_detection_events_risk_score_0_1",
        "detection_events",
        type_="check",
    )
