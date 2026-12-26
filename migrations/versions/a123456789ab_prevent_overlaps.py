from alembic import op

revision = "a123456789ab"
down_revision = "f4cd794b8133"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")

    op.execute("""
        ALTER TABLE bill
        ADD CONSTRAINT no_overlapping_bills
        EXCLUDE USING gist (
            meter_id WITH =,
            tstzrange(period_start, period_end, '[)') WITH &&
        )
    """)

    op.execute("""
        ALTER TABLE tariff_rate
        ADD CONSTRAINT no_overlapping_rates
        EXCLUDE USING gist (
            tariff_id WITH =,
            tstzrange(starts_at, ends_at, '[)') WITH &&
        )
    """)


def downgrade():
    op.execute("""
        ALTER TABLE bill
        DROP CONSTRAINT no_overlapping_bills
    """)

    op.execute("""
        ALTER TABLE tariff_rate
        DROP CONSTRAINT no_overlapping_rates
    """)
