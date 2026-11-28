"""Initial BreatheWise schema

Revision ID: 019634cac6d3
Revises:
Create Date: 2026-11-28 22:29:38.504806

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '019634cac6d3'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    existing_tables = set(sa.inspect(bind).get_table_names())
    created_tables = set()

    def create_table_if_missing(name, *args, **kwargs):
        if name not in existing_tables:
            op.create_table(name, *args, **kwargs)
            created_tables.add(name)

    create_table_if_missing('users',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('email', sa.String(length=180), nullable=False),
    sa.Column('password_hash', sa.String(length=255), nullable=False),
    sa.Column('city', sa.String(length=120), nullable=True),
    sa.Column('latitude', sa.Numeric(precision=10, scale=6), nullable=True),
    sa.Column('longitude', sa.Numeric(precision=10, scale=6), nullable=True),
    sa.Column('preferred_transport', sa.String(length=60), nullable=False),
    sa.Column('occupation', sa.String(length=120), nullable=True),
    sa.Column('lifestyle_preferences', sa.JSON(), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    if 'users' in created_tables:
        op.create_index('ix_users_email', 'users', ['email'], unique=True)

    create_table_if_missing('chat_history',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('session_id', sa.String(length=64), nullable=False),
    sa.Column('role', sa.String(length=20), nullable=False),
    sa.Column('message', sa.Text(), nullable=False),
    sa.Column('context_snapshot', sa.JSON(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    if 'chat_history' in created_tables:
        op.create_index('ix_chat_history_session_id', 'chat_history', ['session_id'], unique=False)
        op.create_index('ix_chat_history_user_id', 'chat_history', ['user_id'], unique=False)

    create_table_if_missing('family_members',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('age_group', sa.String(length=30), nullable=False),
    sa.Column('activity_level', sa.String(length=30), nullable=False),
    sa.Column('sensitivity_category', sa.String(length=40), nullable=False),
    sa.Column('notes', sa.String(length=255), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    if 'family_members' in created_tables:
        op.create_index('ix_family_members_user_id', 'family_members', ['user_id'], unique=False)

    create_table_if_missing('impact_records',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('period_type', sa.String(length=20), nullable=False),
    sa.Column('period_start', sa.Date(), nullable=False),
    sa.Column('actions_completed', sa.Integer(), nullable=False),
    sa.Column('public_transport_trips', sa.Integer(), nullable=False),
    sa.Column('carpool_trips', sa.Integer(), nullable=False),
    sa.Column('active_travel_trips', sa.Integer(), nullable=False),
    sa.Column('energy_saving_actions', sa.Integer(), nullable=False),
    sa.Column('total_co2_saved_kg', sa.Numeric(precision=12, scale=4), nullable=False),
    sa.Column('badges_earned', sa.JSON(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'period_type', 'period_start', name='uq_impact_user_period')
    )
    if 'impact_records' in created_tables:
        op.create_index('ix_impact_records_user_id', 'impact_records', ['user_id'], unique=False)

    create_table_if_missing('pollution_alerts',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('location_name', sa.String(length=160), nullable=False),
    sa.Column('latitude', sa.Numeric(precision=10, scale=6), nullable=False),
    sa.Column('longitude', sa.Numeric(precision=10, scale=6), nullable=False),
    sa.Column('aqi_value', sa.Integer(), nullable=False),
    sa.Column('aqi_standard', sa.String(length=30), nullable=False),
    sa.Column('severity_level', sa.String(length=50), nullable=False),
    sa.Column('advisory_message', sa.Text(), nullable=False),
    sa.Column('is_read', sa.Boolean(), nullable=False),
    sa.Column('triggered_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    if 'pollution_alerts' in created_tables:
        op.create_index('ix_pollution_alerts_user_id', 'pollution_alerts', ['user_id'], unique=False)

    create_table_if_missing('recommendation_history',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('module_type', sa.String(length=40), nullable=False),
    sa.Column('location_name', sa.String(length=160), nullable=False),
    sa.Column('latitude', sa.Numeric(precision=10, scale=6), nullable=False),
    sa.Column('longitude', sa.Numeric(precision=10, scale=6), nullable=False),
    sa.Column('environmental_snapshot', sa.JSON(), nullable=True),
    sa.Column('recommendations_payload', sa.JSON(), nullable=False),
    sa.Column('source_model', sa.String(length=80), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    if 'recommendation_history' in created_tables:
        op.create_index('ix_recommendation_history_user_id', 'recommendation_history', ['user_id'], unique=False)

    create_table_if_missing('saved_locations',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('label', sa.String(length=100), nullable=False),
    sa.Column('city', sa.String(length=120), nullable=False),
    sa.Column('region', sa.String(length=120), nullable=True),
    sa.Column('country', sa.String(length=120), nullable=True),
    sa.Column('latitude', sa.Numeric(precision=10, scale=6), nullable=False),
    sa.Column('longitude', sa.Numeric(precision=10, scale=6), nullable=False),
    sa.Column('is_default', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    if 'saved_locations' in created_tables:
        op.create_index('ix_saved_locations_user_id', 'saved_locations', ['user_id'], unique=False)

    create_table_if_missing('user_preferences',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('theme', sa.String(length=20), nullable=False),
    sa.Column('aqi_standard', sa.String(length=30), nullable=False),
    sa.Column('temperature_unit', sa.String(length=20), nullable=False),
    sa.Column('alert_threshold_aqi', sa.Integer(), nullable=False),
    sa.Column('email_alerts', sa.Boolean(), nullable=False),
    sa.Column('work_schedule', sa.String(length=120), nullable=True),
    sa.Column('school_schedule', sa.String(length=120), nullable=True),
    sa.Column('indoor_purifier_available', sa.Boolean(), nullable=False),
    sa.Column('home_ventilation_type', sa.String(length=80), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id')
    )
    create_table_if_missing('daily_activities',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('family_member_id', sa.Integer(), nullable=True),
    sa.Column('activity_date', sa.Date(), nullable=False),
    sa.Column('category', sa.String(length=40), nullable=False),
    sa.Column('title', sa.String(length=180), nullable=False),
    sa.Column('transport_mode', sa.String(length=60), nullable=True),
    sa.Column('replaced_mode', sa.String(length=60), nullable=True),
    sa.Column('distance_km', sa.Numeric(precision=8, scale=2), nullable=False),
    sa.Column('estimated_co2_saved_kg', sa.Numeric(precision=10, scale=4), nullable=False),
    sa.Column('notes', sa.String(length=255), nullable=True),
    sa.Column('completed', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['family_member_id'], ['family_members.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    if 'daily_activities' in created_tables:
        op.create_index('ix_daily_activities_activity_date', 'daily_activities', ['activity_date'], unique=False)
        op.create_index('ix_daily_activities_user_id', 'daily_activities', ['user_id'], unique=False)


def downgrade():
    raise NotImplementedError(
        "The initial schema migration is intentionally irreversible to protect application data."
    )
