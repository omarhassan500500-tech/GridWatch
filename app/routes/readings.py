from flask import Blueprint, render_template, request
from app import db
from app.models import Reading, Meter, Household
from sqlalchemy import or_, func
from datetime import datetime, timedelta, timezone

readings_bp = Blueprint("readings", __name__)


# Display and filter electricity readings
@readings_bp.route("/readings")
def readings():

    search = request.args.get("search", "").strip()

    selected_date = request.args.get("date", "").strip()

    page = request.args.get("page", 1, type=int)
    page = max(page, 1)

    per_page = 20

    query = db.session.query(
        Reading.reading_id,
        Reading.start_time,
        Reading.energy_kwh,
        Meter.serial_number,
        Household.contact_name
    ).select_from(Reading).join(
        Meter,
        Reading.meter_id == Meter.meter_id
    ).join(
        Household,
        Meter.household_id == Household.household_id
    )

    # Search by customer or meter
    if search:

        query = query.filter(
            or_(
                Meter.serial_number.ilike(f"%{search}%"),
                Household.contact_name.ilike(f"%{search}%")
            )
        )

    # Filter by date in UTC
    if selected_date:

        try:
            start = datetime.strptime(
                selected_date, "%Y-%m-%d"
            ).replace(tzinfo=timezone.utc)

            end = start + timedelta(days=1)

            query = query.filter(
                Reading.start_time >= start,
                Reading.start_time < end
            )

        except (ValueError, OverflowError):
            return "Invalid date", 400

    # Calculate statistics
    total_readings = query.count()

    total_consumption = query.with_entities(
        func.sum(Reading.energy_kwh)
    ).scalar() or 0

    average_consumption = query.with_entities(
        func.avg(Reading.energy_kwh)
    ).scalar() or 0

    # Pagination
    total_pages = max(
        1, (total_readings + per_page - 1) // per_page
    )

    page = min(page, total_pages)

    billed_check = db.session.query(Bill.bill_id).filter(
        Bill.meter_id == Reading.meter_id,
        Bill.period_start < Reading.start_time + timedelta(minutes=30),
        Bill.period_end > Reading.start_time
    ).correlate(Reading).exists()

    query = query.add_columns(
        billed_check.label("billed")
    )

    records = query.order_by(
        Reading.start_time.desc(),
        Reading.reading_id.desc()
    ).offset(
        (page - 1) * per_page
    ).limit(per_page).all()

    return render_template(
        "readings.html",
        readings=records,
        search=search,
        selected_date=selected_date,
        total_readings=total_readings,
        total_consumption=round(total_consumption, 3),
        average_consumption=round(average_consumption, 3),
        page=page,
        total_pages=total_pages
    )


from flask import redirect, url_for
from app.models import Bill
from decimal import Decimal, InvalidOperation
from sqlalchemy.exc import IntegrityError


# Add a new electricity reading
@readings_bp.route("/readings/add", methods=["GET", "POST"])
def add_reading():

    meters = db.session.query(
        Meter.meter_id,
        Meter.serial_number,
        Household.contact_name
    ).join(
        Household,
        Meter.household_id == Household.household_id
    ).filter(
        Meter.status == "active"
    ).order_by(
        Meter.serial_number
    ).all()

    error = None

    if request.method == "POST":

        meter_id = request.form.get("meter_id", type=int)
        reading_date = request.form.get("reading_date", "")
        reading_time = request.form.get("reading_time", "")
        energy = request.form.get("energy_kwh", "")

        meter = db.session.get(Meter, meter_id) if meter_id else None

        try:
            start_time = datetime.strptime(
                reading_date + " " + reading_time,
                "%Y-%m-%d %H:%M"
            ).replace(tzinfo=timezone.utc)

        except ValueError:
            start_time = None

        try:
            energy_kwh = Decimal(energy)
        except InvalidOperation:
            energy_kwh = None

        if not meter or meter.status != "active":
            error = "Please select an active meter."

        elif start_time is None:
            error = "Invalid date or time."

        elif start_time.minute not in [0, 30]:
            error = "Readings must be at 30-minute intervals."

        elif start_time.date() < meter.installed_on:
            error = "Reading cannot be before installation."

        elif energy_kwh is None or not energy_kwh.is_finite():
            error = "Invalid consumption value."

        elif energy_kwh < 0:
            error = "Consumption cannot be negative."

        elif energy_kwh >= 10000000:
            error = "Consumption value is too large."

        elif energy_kwh.as_tuple().exponent < -7:
            error = "Maximum 7 decimal places allowed."

        else:

            existing = Reading.query.filter_by(
                meter_id=meter_id,
                start_time=start_time
            ).first()

            billed = Bill.query.filter(
                Bill.meter_id == meter_id,
                Bill.period_start < start_time + timedelta(minutes=30),
                Bill.period_end > start_time
            ).first()

            if existing:
                error = "A reading already exists for this meter and time."

            elif billed:
                error = "This period has already been billed."

            else:

                reading = Reading(
                    meter_id=meter_id,
                    start_time=start_time,
                    energy_kwh=energy_kwh
                )

                try:
                    db.session.add(reading)
                    db.session.commit()

                    return redirect(
                        url_for("readings.readings", message="added")
                    )

                except IntegrityError:
                    db.session.rollback()
                    error = "Unable to save the reading."

    return render_template(
        "add_reading.html",
        meters=meters,
        error=error
    )


# Check whether a reading has already been billed
def is_billed(reading):

    return Bill.query.filter(
        Bill.meter_id == reading.meter_id,
        Bill.period_start < reading.start_time + timedelta(minutes=30),
        Bill.period_end > reading.start_time
    ).first() is not None


# Edit electricity consumption
@readings_bp.route("/readings/edit/<int:id>", methods=["POST"])
def edit_reading(id):

    from flask import abort

    if request.headers.get("Origin") != request.host_url.rstrip("/"):
        abort(403)

    reading = db.get_or_404(Reading, id)

    if is_billed(reading):
        return redirect(
            url_for("readings.readings", message="locked")
        )

    try:
        energy = Decimal(request.form.get("energy_kwh", ""))

        if (
            not energy.is_finite()
            or energy < 0
            or energy >= 10000000
            or energy.as_tuple().exponent < -7
        ):
            raise InvalidOperation

    except InvalidOperation:
        return redirect(
            url_for("readings.readings", message="invalid")
        )

    try:
        reading.energy_kwh = energy
        db.session.commit()

        return redirect(
            url_for("readings.readings", message="updated")
        )

    except IntegrityError:
        db.session.rollback()

        return redirect(
            url_for("readings.readings", message="error")
        )


# Delete an electricity reading
@readings_bp.route("/readings/delete/<int:id>", methods=["POST"])
def delete_reading(id):

    from flask import abort

    if request.headers.get("Origin") != request.host_url.rstrip("/"):
        abort(403)

    reading = db.get_or_404(Reading, id)

    if is_billed(reading):
        return redirect(
            url_for("readings.readings", message="locked")
        )

    try:
        db.session.delete(reading)
        db.session.commit()

        return redirect(
            url_for("readings.readings", message="deleted")
        )

    except IntegrityError:
        db.session.rollback()

        return redirect(
            url_for("readings.readings", message="error")
        )

