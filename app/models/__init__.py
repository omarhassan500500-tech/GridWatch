from app import db


class Household(db.Model):
    __tablename__ = "household"

    household_id = db.Column(db.BigInteger, primary_key=True)
    contact_name = db.Column(db.Text, nullable=False)
    address = db.Column(db.Text, nullable=False)
    email = db.Column(db.Text)
    phone = db.Column(db.Text)


class Tariff(db.Model):
    __tablename__ = "tariff"

    tariff_id = db.Column(db.BigInteger, primary_key=True)
    plan_name = db.Column(db.Text, nullable=False, unique=True)
    type = db.Column(db.Text, nullable=False)

    __table_args__ = (
        db.CheckConstraint("type IN ('Std', 'ToU')"),
    )


class Meter(db.Model):
    __tablename__ = "meter"

    meter_id = db.Column(db.BigInteger, primary_key=True)

    household_id = db.Column(
        db.BigInteger,
        db.ForeignKey("household.household_id"),
        nullable=False
    )

    tariff_id = db.Column(
        db.BigInteger,
        db.ForeignKey("tariff.tariff_id"),
        nullable=False
    )

    serial_number = db.Column(db.Text, unique=True, nullable=False)
    installed_on = db.Column(db.Date, nullable=False)
    status = db.Column(db.Text, nullable=False, default="active")

    __table_args__ = (
        db.CheckConstraint("status IN ('active', 'inactive')"),
    )


class Reading(db.Model):
    __tablename__ = "reading"

    reading_id = db.Column(db.BigInteger, primary_key=True)

    meter_id = db.Column(
        db.BigInteger,
        db.ForeignKey("meter.meter_id"),
        nullable=False
    )

    start_time = db.Column(db.DateTime(timezone=True), nullable=False)
    energy_kwh = db.Column(db.Numeric(14, 7), nullable=False)

    __table_args__ = (
        db.UniqueConstraint("meter_id", "start_time"),
        db.CheckConstraint("energy_kwh >= 0"),
    )


class TariffRate(db.Model):
    __tablename__ = "tariff_rate"

    rate_id = db.Column(db.BigInteger, primary_key=True)

    tariff_id = db.Column(
        db.BigInteger,
        db.ForeignKey("tariff.tariff_id"),
        nullable=False
    )

    price_per_kwh = db.Column(db.Numeric(12, 6), nullable=False)
    starts_at = db.Column(db.DateTime(timezone=True), nullable=False)
    ends_at = db.Column(db.DateTime(timezone=True))

    __table_args__ = (
        db.CheckConstraint("price_per_kwh >= 0"),
        db.CheckConstraint("ends_at IS NULL OR ends_at > starts_at"),
    )


class Bill(db.Model):
    __tablename__ = "bill"

    bill_id = db.Column(db.BigInteger, primary_key=True)

    meter_id = db.Column(
        db.BigInteger,
        db.ForeignKey("meter.meter_id"),
        nullable=False
    )

    tariff_id = db.Column(
        db.BigInteger,
        db.ForeignKey("tariff.tariff_id"),
        nullable=False
    )

    period_start = db.Column(db.DateTime(timezone=True), nullable=False)
    period_end = db.Column(db.DateTime(timezone=True), nullable=False)
    issued_on = db.Column(db.Date, nullable=False)
    due_on = db.Column(db.Date, nullable=False)
    status = db.Column(db.Text, nullable=False, default="issued")
    total_kwh = db.Column(db.Numeric(20, 7), nullable=False)
    total_amount = db.Column(db.Numeric(18, 2), nullable=False)

    __table_args__ = (
        db.CheckConstraint("period_end > period_start"),
        db.CheckConstraint("due_on >= issued_on"),
        db.CheckConstraint("total_kwh >= 0"),
        db.CheckConstraint("total_amount >= 0"),
        db.CheckConstraint("status IN ('issued', 'paid')"),
    )
