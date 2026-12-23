"""Align transaction types with PaySim

Revision ID: f7ed403620c8
Revises: 4e11d834e18f
Create Date: 2026-12-23 22:04:44.484744

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f7ed403620c8'
down_revision = '4e11d834e18f'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('transactions') as batch_op:
        batch_op.drop_constraint('ck_transactions_type', type_='check')
        batch_op.create_check_constraint(
            'ck_transactions_type',
            "transaction_type IN ('CASH_IN', 'CASH_OUT', 'DEBIT', 'PAYMENT', 'TRANSFER')",
        )


def downgrade():
    with op.batch_alter_table('transactions') as batch_op:
        batch_op.drop_constraint('ck_transactions_type', type_='check')
        batch_op.create_check_constraint(
            'ck_transactions_type',
            "transaction_type IN ('CASH-IN', 'CASH-OUT', 'DEBIT', 'PAYMENT', 'TRANSFER')",
        )
