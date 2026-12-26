from flask import Blueprint, render_template, request, redirect, url_for
from app import db
from app.models import Meter, Household, Tariff, Reading, Bill
from datetime import date
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

meters_bp = Blueprint("meters", __name__)


# Display and search meters
@meters_bp.route("/meters")
def meters():

    search = request.args.get("search", "").strip()

    query = db.session.query(
        Meter.meter_id,
        Meter.serial_number,
        Meter.installed_on,
        Meter.status,
        Household.contact_name,
        Household.address,
        Tariff.plan_name
    ).join(
        Household,
        Meter.household_id == Household.household_id
    ).join(
        Tariff,
        Meter.tariff_id == Tariff.tariff_id
    )

    if search:
        query = query.filter(
            or_(
                Meter.serial_number.ilike(f"%{search}%"),
                Household.contact_name.ilike(f"%{search}%"),
                Household.address.ilike(f"%{search}%"),
                Tariff.plan_name.ilike(f"%{search}%")
            )
        )

    all_meters = query.order_by(Meter.meter_id).all()

    total_meters = Meter.query.count()

    active_meters = Meter.query.filter_by(
        status="active"
    ).count()

    inactive_meters = Meter.query.filter_by(
        status="inactive"
    ).count()

    return render_template(
        "meters.html",
        meters=all_meters,
        search=search,
        total_meters=total_meters,
        active_meters=active_meters,
        inactive_meters=inactive_meters
    )




from datetime import date
from sqlalchemy.exc import IntegrityError


# Add a new electricity meter
@meters_bp.route("/meters/add", methods=["GET", "POST"])
def add_meter():

    customers = Household.query.order_by(
        Household.contact_name
    ).all()

    tariffs = Tariff.query.order_by(
        Tariff.plan_name
    ).all()

    error = None

    if request.method == "POST":

        household_id = request.form.get(
            "household_id", type=int
        )

        tariff_id = request.form.get(
            "tariff_id", type=int
        )

        serial_number = request.form.get(
            "serial_number", ""
        ).strip().upper()

        installed_on = request.form.get("installed_on", "")
        status = request.form.get("status", "")

        try:
            installation_date = date.fromisoformat(installed_on)
        except ValueError:
            installation_date = None

        existing_meter = Meter.query.filter_by(
            serial_number=serial_number
        ).first()

        if not household_id or not tariff_id or not serial_number:
            error = "Please fill in all required fields."

        elif not db.session.get(Household, household_id):
            error = "Customer does not exist."

        elif not db.session.get(Tariff, tariff_id):
            error = "Tariff does not exist."

        elif existing_meter:
            error = "This serial number already exists."

        elif installation_date is None:
            error = "Please enter a valid installation date."

        elif status not in ["active", "inactive"]:
            error = "Invalid meter status."

        else:
            meter = Meter(
                household_id=household_id,
                tariff_id=tariff_id,
                serial_number=serial_number,
                installed_on=installation_date,
                status=status
            )

            try:
                db.session.add(meter)
                db.session.commit()

                return redirect(url_for("meters.meters"))

            except IntegrityError:
                db.session.rollback()
                error = "Check the serial number and selected records."

    return render_template(
        "add_meter.html",
        customers=customers,
        tariffs=tariffs,
        error=error
    )


# Edit meter information
@meters_bp.route("/meters/edit/<int:id>", methods=["GET", "POST"])
def edit_meter(id):

    meter = db.get_or_404(Meter, id)

    customer = db.get_or_404(
        Household, meter.household_id
    )

    tariff = db.get_or_404(
        Tariff, meter.tariff_id
    )

    error = None

    if request.method == "POST":

        status = request.form.get("status", "")
        installed_on = request.form.get("installed_on", "")

        try:
            installation_date = date.fromisoformat(installed_on)
        except ValueError:
            installation_date = None

        first_reading = Reading.query.filter_by(
            meter_id=id
        ).order_by(Reading.start_time).first()

        first_bill = Bill.query.filter_by(
            meter_id=id
        ).order_by(Bill.period_start).first()

        if status not in ["active", "inactive"]:
            error = "Invalid meter status."

        elif installation_date is None:
            error = "Invalid installation date."

        elif first_reading and installation_date > first_reading.start_time.date():
            error = "Installation cannot be after the first reading."

        elif first_bill and installation_date > first_bill.period_start.date():
            error = "Installation cannot be after the first billing period."

        else:

            meter.status = status
            meter.installed_on = installation_date

            try:
                db.session.commit()
                return redirect(url_for("meters.meters"))

            except Exception:
                db.session.rollback()
                error = "Unable to update meter."

    return render_template(
        "edit_meter.html",
        meter=meter,
        customer=customer,
        tariff=tariff,
        error=error
    )


# Delete a meter
@meters_bp.route("/meters/delete/<int:id>", methods=["POST"])
def delete_meter(id):

    from flask import abort

    if request.headers.get("Origin") != request.host_url.rstrip("/"):
        abort(403)

    meter = db.get_or_404(Meter, id)

    has_readings = Reading.query.filter_by(
        meter_id=id
    ).first()

    has_bills = Bill.query.filter_by(
        meter_id=id
    ).first()

    if has_readings or has_bills:

        return redirect(
            url_for("meters.meters", message="protected")
        )

    try:
        db.session.delete(meter)
        db.session.commit()

        return redirect(
            url_for("meters.meters", message="deleted")
        )

    except IntegrityError:
        db.session.rollback()

        return redirect(
            url_for("meters.meters", message="error")
        )
