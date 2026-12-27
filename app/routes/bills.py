
from flask import (
    Blueprint, render_template, request,
    redirect, url_for
)

from datetime import datetime, timezone, timedelta
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import (
    Bill, Meter, Household,
    Reading, Tariff, TariffRate
)


bills_bp = Blueprint("bills", __name__)


# BILL DIRECTORY

@bills_bp.route("/bills")
def bills():

    search = request.args.get("search", "").strip()
    status = request.args.get("status", "")

    today = datetime.now(timezone.utc).date()

    query = db.session.query(
        Bill,
        Meter.serial_number,
        Household.contact_name,
        Tariff.plan_name
    ).join(
        Meter,
        Bill.meter_id == Meter.meter_id
    ).join(
        Household,
        Meter.household_id == Household.household_id
    ).join(
        Tariff,
        Bill.tariff_id == Tariff.tariff_id
    )

    if search:
        query = query.filter(
            or_(
                Meter.serial_number.ilike(f"%{search}%"),
                Household.contact_name.ilike(f"%{search}%"),
                Tariff.plan_name.ilike(f"%{search}%")
            )
        )

    if status == "paid":
        query = query.filter(Bill.status == "paid")

    elif status == "issued":
        query = query.filter(Bill.status == "issued")

    elif status == "overdue":
        query = query.filter(
            Bill.status == "issued",
            Bill.due_on < today
        )

    records = query.order_by(
        Bill.bill_id.desc()
    ).all()

    all_bills = Bill.query.all()

    total_bills = len(all_bills)

    total_revenue = sum(
        (b.total_amount for b in all_bills),
        Decimal("0")
    )

    paid_amount = sum(
        (b.total_amount for b in all_bills
         if b.status == "paid"),
        Decimal("0")
    )

    outstanding = total_revenue - paid_amount

    return render_template(
        "bills.html",
        bills=records,
        total_bills=total_bills,
        total_revenue=total_revenue,
        paid_amount=paid_amount,
        outstanding=outstanding,
        search=search,
        status=status,
        today=today
    )


# CALCULATE ELECTRICITY BILL

def calculate_bill(meter, start, end):

    if end <= start:
        raise ValueError(
            "End time must be after start time."
        )

    if end > datetime.now(timezone.utc):
        raise ValueError(
            "Cannot bill future electricity consumption."
        )

    if start.date() < meter.installed_on:
        raise ValueError(
            "This meter was not installed yet."
        )

    if start.minute not in (0, 30) or end.minute not in (0, 30):
        raise ValueError(
            "Use 30-minute intervals."
        )

    existing = Bill.query.filter(
        Bill.meter_id == meter.meter_id,
        Bill.period_start < end,
        Bill.period_end > start
    ).first()

    if existing:
        raise ValueError(
            "A bill already exists for this period."
        )

    readings = Reading.query.filter(
        Reading.meter_id == meter.meter_id,
        Reading.start_time >= start,
        Reading.start_time < end
    ).order_by(
        Reading.start_time
    ).with_for_update().all()

    if not readings:
        raise ValueError(
            "No electricity readings found."
        )

    interval = timedelta(minutes=30)

    expected_count = (end - start) // interval

    if len(readings) != expected_count:
        raise ValueError(
            "Missing electricity readings. "
            "The billing period is incomplete."
        )

    rates = TariffRate.query.filter(
        TariffRate.tariff_id == meter.tariff_id,
        TariffRate.starts_at < end,
        or_(
            TariffRate.ends_at.is_(None),
            TariffRate.ends_at > start
        )
    ).with_for_update().all()

    total_kwh = Decimal("0")
    total_amount = Decimal("0")

    expected_time = start

    for reading in readings:

        if reading.start_time != expected_time:
            raise ValueError(
                "A reading is missing or has an invalid time."
            )

        matching_rates = [
            rate for rate in rates
            if rate.starts_at <= reading.start_time
            and (
                rate.ends_at is None
                or rate.ends_at >= reading.start_time + interval
            )
        ]

        if len(matching_rates) != 1:
            raise ValueError(
                "Missing or overlapping electricity rates."
            )

        rate = matching_rates[0]

        if (
            not reading.energy_kwh.is_finite()
            or reading.energy_kwh < 0
            or not rate.price_per_kwh.is_finite()
            or rate.price_per_kwh < 0
        ):
            raise ValueError("Invalid reading or price.")

        total_kwh += reading.energy_kwh

        total_amount += (
            reading.energy_kwh * rate.price_per_kwh
        )

        expected_time += interval

    total_amount = total_amount.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    return total_kwh, total_amount, len(readings)


# GENERATE NEW BILL

@bills_bp.route(
    "/bills/generate",
    methods=["GET", "POST"]
)
def generate_bill():

    error = None
    preview = None

    meters = db.session.query(
        Meter,
        Household.contact_name,
        Tariff.plan_name
    ).join(
        Household,
        Meter.household_id == Household.household_id
    ).join(
        Tariff,
        Meter.tariff_id == Tariff.tariff_id
    ).order_by(
        Meter.serial_number
    ).all()

    if request.method == "POST":

        try:

            meter_id = request.form.get(
                "meter_id", type=int
            )

            meter = Meter.query.filter_by(
                meter_id=meter_id
            ).populate_existing().with_for_update().first()

            if not meter:
                raise ValueError("Select a valid meter.")

            Tariff.query.filter_by(
                tariff_id=meter.tariff_id
            ).with_for_update().first_or_404()

            try:

                start = datetime.strptime(
                    request.form.get("start", ""),
                    "%Y-%m-%dT%H:%M"
                ).replace(tzinfo=timezone.utc)

                end = datetime.strptime(
                    request.form.get("end", ""),
                    "%Y-%m-%dT%H:%M"
                ).replace(tzinfo=timezone.utc)

            except ValueError:
                raise ValueError(
                    "Enter valid dates and times."
                )

            kwh, amount, count = calculate_bill(
                meter, start, end
            )

            today = datetime.now(timezone.utc).date()

            due = today + timedelta(days=14)

            preview = {
                "meter_id": meter.meter_id,
                "serial": meter.serial_number,
                "start": start,
                "end": end,
                "kwh": kwh,
                "amount": amount,
                "count": count,
                "due": due
            }

            if request.form.get("action") == "confirm":

                bill = Bill(
                    meter_id=meter.meter_id,
                    tariff_id=meter.tariff_id,
                    period_start=start,
                    period_end=end,
                    issued_on=today,
                    due_on=due,
                    status="issued",
                    total_kwh=kwh,
                    total_amount=amount
                )

                db.session.add(bill)
                db.session.commit()

                return redirect(
                    url_for(
                        "bills.invoice",
                        bill_id=bill.bill_id
                    )
                )

        except ValueError as exc:

            db.session.rollback()
            error = str(exc)
            preview = None

        except IntegrityError:

            db.session.rollback()
            error = "This bill conflicts with an existing bill."
            preview = None

    return render_template(
        "generate_bill.html",
        meters=meters,
        error=error,
        preview=preview
    )


# VIEW INVOICE

@bills_bp.route("/bills/<int:bill_id>")
def invoice(bill_id):

    bill = Bill.query.get_or_404(bill_id)

    meter = Meter.query.get_or_404(
        bill.meter_id
    )

    customer = Household.query.get_or_404(
        meter.household_id
    )

    tariff = Tariff.query.get_or_404(
        bill.tariff_id
    )

    return render_template(
        "invoice.html",
        bill=bill,
        meter=meter,
        customer=customer,
        tariff=tariff,
        today=datetime.now(timezone.utc).date()
    )


# MARK BILL AS PAID

@bills_bp.route(
    "/bills/pay/<int:bill_id>",
    methods=["POST"]
)
def pay_bill(bill_id):

    bill = Bill.query.filter_by(
        bill_id=bill_id
    ).with_for_update().first_or_404()

    if bill.status == "issued":

        bill.status = "paid"

        db.session.commit()

    return redirect(
        url_for(
            "bills.invoice",
            bill_id=bill_id
        )
    )
