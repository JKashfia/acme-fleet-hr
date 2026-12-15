"""Initial schema: all 10 tables, unique constraints and indexes

Revision ID: 0001
Revises: 
Create Date: 2026-12-15 16:19:04.455044

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0001'
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('companies',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=200), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('name')
    )
    op.create_table('drivers',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('full_name', sa.String(length=200), nullable=False),
    sa.Column('phone', sa.String(length=30), nullable=False),
    sa.Column('email', sa.String(length=254), nullable=False),
    sa.Column('language', sa.String(length=2), nullable=False),
    sa.Column('licence_number', sa.String(length=40), nullable=False),
    sa.Column('licence_expiry', sa.Date(), nullable=False),
    sa.CheckConstraint("language IN ('en', 'bn')", name='ck_drivers_language'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('company_id', 'licence_number', name='uq_drivers_company_licence')
    )
    with op.batch_alter_table('drivers', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_drivers_company_id'), ['company_id'], unique=False)

    op.create_table('letter_templates',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('key', sa.String(length=100), nullable=False),
    sa.Column('subject_en', sa.String(length=300), nullable=False),
    sa.Column('body_en', sa.Text(), nullable=False),
    sa.Column('subject_bn', sa.String(length=300), nullable=False),
    sa.Column('body_bn', sa.Text(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('company_id', 'key', name='uq_templates_company_key')
    )
    with op.batch_alter_table('letter_templates', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_letter_templates_company_id'), ['company_id'], unique=False)

    op.create_table('trucks',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('plate_number', sa.String(length=40), nullable=False),
    sa.Column('registration_expiry', sa.Date(), nullable=False),
    sa.Column('insurance_expiry', sa.Date(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('company_id', 'plate_number', name='uq_trucks_company_plate')
    )
    with op.batch_alter_table('trucks', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_trucks_company_id'), ['company_id'], unique=False)

    op.create_table('letter_rules',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('template_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=200), nullable=False),
    sa.Column('fact', sa.String(length=40), nullable=False),
    sa.Column('op', sa.String(length=2), nullable=False),
    sa.Column('value', sa.Integer(), nullable=False),
    sa.Column('window_days', sa.Integer(), nullable=True),
    sa.Column('cooldown_days', sa.Integer(), nullable=False),
    sa.Column('active', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.CheckConstraint("fact IN ('licence_days_to_expiry', 'blocked_starts')", name='ck_rules_fact'),
    sa.CheckConstraint("op IN ('<', '<=', '>', '>=', '==')", name='ck_rules_op'),
    sa.CheckConstraint('cooldown_days BETWEEN 1 AND 365', name='ck_rules_cooldown'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
    sa.ForeignKeyConstraint(['template_id'], ['letter_templates.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('letter_rules', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_letter_rules_company_id'), ['company_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_letter_rules_template_id'), ['template_id'], unique=False)
        batch_op.create_index('uq_rules_one_active_per_template', ['company_id', 'template_id'], unique=True, sqlite_where=sa.text('active = 1'))

    op.create_table('trips',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('truck_id', sa.Integer(), nullable=False),
    sa.Column('driver_id', sa.Integer(), nullable=False),
    sa.Column('origin', sa.String(length=200), nullable=False),
    sa.Column('destination', sa.String(length=200), nullable=False),
    sa.Column('planned_date', sa.Date(), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('started_at', sa.DateTime(), nullable=True),
    sa.Column('completed_at', sa.DateTime(), nullable=True),
    sa.Column('cancelled_at', sa.DateTime(), nullable=True),
    sa.CheckConstraint("status IN ('assigned', 'started', 'completed', 'cancelled')", name='ck_trips_status'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
    sa.ForeignKeyConstraint(['driver_id'], ['drivers.id'], ),
    sa.ForeignKeyConstraint(['truck_id'], ['trucks.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('trips', schema=None) as batch_op:
        batch_op.create_index('ix_trips_company_planned', ['company_id', 'planned_date'], unique=False)
        batch_op.create_index('ix_trips_company_status', ['company_id', 'status'], unique=False)
        batch_op.create_index(batch_op.f('ix_trips_driver_id'), ['driver_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_trips_truck_id'), ['truck_id'], unique=False)

    op.create_table('users',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('username', sa.String(length=100), nullable=False),
    sa.Column('password_hash', sa.String(length=200), nullable=False),
    sa.Column('role', sa.String(length=20), nullable=False),
    sa.Column('driver_id', sa.Integer(), nullable=True),
    sa.CheckConstraint("(role = 'driver') = (driver_id IS NOT NULL)", name='ck_users_driver_link'),
    sa.CheckConstraint("role IN ('fleet_manager', 'hr_officer', 'driver')", name='ck_users_role'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
    sa.ForeignKeyConstraint(['driver_id'], ['drivers.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('driver_id'),
    sa.UniqueConstraint('username')
    )
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_users_company_id'), ['company_id'], unique=False)

    op.create_table('blocked_start_events',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('driver_id', sa.Integer(), nullable=False),
    sa.Column('trip_id', sa.Integer(), nullable=False),
    sa.Column('occurred_at', sa.DateTime(), nullable=False),
    sa.Column('failures', sa.JSON(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
    sa.ForeignKeyConstraint(['driver_id'], ['drivers.id'], ),
    sa.ForeignKeyConstraint(['trip_id'], ['trips.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('blocked_start_events', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_blocked_start_events_company_id'), ['company_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_blocked_start_events_trip_id'), ['trip_id'], unique=False)
        batch_op.create_index('ix_blocked_starts_driver_time', ['driver_id', 'occurred_at'], unique=False)

    op.create_table('idempotency_records',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('key', sa.String(length=200), nullable=False),
    sa.Column('request_hash', sa.String(length=64), nullable=False),
    sa.Column('status_code', sa.Integer(), nullable=False),
    sa.Column('response_body', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'key', name='uq_idempotency_user_key')
    )
    with op.batch_alter_table('idempotency_records', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_idempotency_records_company_id'), ['company_id'], unique=False)

    op.create_table('letters',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('driver_id', sa.Integer(), nullable=False),
    sa.Column('template_id', sa.Integer(), nullable=False),
    sa.Column('rule_id', sa.Integer(), nullable=False),
    sa.Column('language', sa.String(length=2), nullable=False),
    sa.Column('subject', sa.String(length=300), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('to_email', sa.String(length=254), nullable=False),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('attempts', sa.Integer(), nullable=False),
    sa.Column('next_attempt_at', sa.DateTime(), nullable=True),
    sa.Column('last_error', sa.String(length=500), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('sent_at', sa.DateTime(), nullable=True),
    sa.CheckConstraint("language IN ('en', 'bn')", name='ck_letters_language'),
    sa.CheckConstraint("status IN ('pending', 'sent', 'failed')", name='ck_letters_status'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
    sa.ForeignKeyConstraint(['driver_id'], ['drivers.id'], ),
    sa.ForeignKeyConstraint(['rule_id'], ['letter_rules.id'], ),
    sa.ForeignKeyConstraint(['template_id'], ['letter_templates.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('letters', schema=None) as batch_op:
        batch_op.create_index('ix_letters_cooldown', ['company_id', 'driver_id', 'template_id', 'created_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_letters_driver_id'), ['driver_id'], unique=False)
        batch_op.create_index('ix_letters_due', ['status', 'next_attempt_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_letters_rule_id'), ['rule_id'], unique=False)



def downgrade() -> None:
    with op.batch_alter_table('letters', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_letters_rule_id'))
        batch_op.drop_index('ix_letters_due')
        batch_op.drop_index(batch_op.f('ix_letters_driver_id'))
        batch_op.drop_index('ix_letters_cooldown')

    op.drop_table('letters')
    with op.batch_alter_table('idempotency_records', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_idempotency_records_company_id'))

    op.drop_table('idempotency_records')
    with op.batch_alter_table('blocked_start_events', schema=None) as batch_op:
        batch_op.drop_index('ix_blocked_starts_driver_time')
        batch_op.drop_index(batch_op.f('ix_blocked_start_events_trip_id'))
        batch_op.drop_index(batch_op.f('ix_blocked_start_events_company_id'))

    op.drop_table('blocked_start_events')
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_users_company_id'))

    op.drop_table('users')
    with op.batch_alter_table('trips', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_trips_truck_id'))
        batch_op.drop_index(batch_op.f('ix_trips_driver_id'))
        batch_op.drop_index('ix_trips_company_status')
        batch_op.drop_index('ix_trips_company_planned')

    op.drop_table('trips')
    with op.batch_alter_table('letter_rules', schema=None) as batch_op:
        batch_op.drop_index('uq_rules_one_active_per_template', sqlite_where=sa.text('active = 1'))
        batch_op.drop_index(batch_op.f('ix_letter_rules_template_id'))
        batch_op.drop_index(batch_op.f('ix_letter_rules_company_id'))

    op.drop_table('letter_rules')
    with op.batch_alter_table('trucks', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_trucks_company_id'))

    op.drop_table('trucks')
    with op.batch_alter_table('letter_templates', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_letter_templates_company_id'))

    op.drop_table('letter_templates')
    with op.batch_alter_table('drivers', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_drivers_company_id'))

    op.drop_table('drivers')
    op.drop_table('companies')
