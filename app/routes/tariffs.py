from datetime import datetime, timezone

from flask import Blueprint, render_template, request
from sqlalchemy import or_

from app import db
from app.models import Tariff, TariffRate


tariffs_bp = Blueprint("tariffs", __name__)


@tariffs_bp.route("/tariffs")
def tariffs():

    search = request.args.get("search", "").strip()

    query = Tariff.query

    if search:
        query = query.filter(
            or_(
                Tariff.plan_name.ilike(f"%{search}%"),
                Tariff.type.ilike(f"%{search}%")
            )
        )

    all_tariffs = query.order_by(
        Tariff.tariff_id
    ).all()

    total_tariffs = Tariff.query.count()

    standard_tariffs = Tariff.query.filter_by(
        type="Std"
    ).count()

    tou_tariffs = Tariff.query.filter_by(
        type="ToU"
    ).count()

    rates = TariffRate.query.order_by(
        TariffRate.tariff_id,
        TariffRate.starts_at.desc()
    ).all()

    rates_by_tariff = {}

    for rate in rates:
        rates_by_tariff.setdefault(
            rate.tariff_id, []
        ).append(rate)

    return render_template(
        "tariffs.html",
        tariffs=all_tariffs,
        locked_tariffs={
            tariff.tariff_id
            for tariff in all_tariffs
            if tariff_is_locked(tariff.tariff_id)
        },
        rates_by_tariff=rates_by_tariff,
        total_tariffs=total_tariffs,
        standard_tariffs=standard_tariffs,
        tou_tariffs=tou_tariffs,
        search=search,
        now=datetime.now(timezone.utc)
    )


from decimal import Decimal, InvalidOperation
from flask import redirect, url_for
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError


@tariffs_bp.route("/tariffs/add", methods=["GET", "POST"])
def add_tariff():

    error = None

    if request.method == "POST":

        plan_name = request.form.get("plan_name", "").strip()
        plan_type = request.form.get("type", "")
        price_text = request.form.get("price", "").strip()
        start_text = request.form.get("starts_at", "")
        end_text = request.form.get("ends_at", "")

        try:
            if not plan_name:
                raise ValueError("Please enter a plan name.")

            if plan_type not in ("Std", "ToU"):
                raise ValueError("Please select a valid plan type.")

            price = Decimal(price_text)

            if not price.is_finite() or price < 0:
                raise ValueError("Enter a valid non-negative price.")

            if price > Decimal("999999.999999"):
                raise ValueError("The price is too large.")

            if price.as_tuple().exponent < -6:
                raise ValueError("Use at most 6 decimal places.")

            try:
                start = datetime.strptime(
                    start_text, "%Y-%m-%dT%H:%M"
                ).replace(tzinfo=timezone.utc)

                end = None

                if end_text:
                    end = datetime.strptime(
                        end_text, "%Y-%m-%dT%H:%M"
                    ).replace(tzinfo=timezone.utc)

            except ValueError:
                raise ValueError("Enter valid dates and times.")

            if end and end <= start:
                raise ValueError(
                    "End date must be after start date."
                )

            if start.minute not in (0, 30) or (
                end and end.minute not in (0, 30)
            ):
                raise ValueError(
                    "Times must start at minute 00 or 30."
                )

            existing = Tariff.query.filter(
                func.lower(Tariff.plan_name) == plan_name.lower()
            ).first()

            if existing:
                raise ValueError(
                    "A tariff with this name already exists."
                )

            tariff = Tariff(
                plan_name=plan_name,
                type=plan_type
            )

            db.session.add(tariff)
            db.session.flush()

            rate = TariffRate(
                tariff_id=tariff.tariff_id,
                price_per_kwh=price,
                starts_at=start,
                ends_at=end
            )

            db.session.add(rate)
            db.session.commit()

            return redirect(
                url_for("tariffs.tariffs", message="added")
            )

        except InvalidOperation:
            db.session.rollback()
            error = "Please enter a valid electricity price."

        except ValueError as exc:
            db.session.rollback()
            error = str(exc)

        except IntegrityError:
            db.session.rollback()
            error = "Could not save this tariff. Check its name and rate."

    return render_template(
        "add_tariff.html",
        error=error
    )


from app.models import Meter, Bill
from flask import abort


def tariff_is_locked(tariff_id):

    has_meter = Meter.query.filter_by(
        tariff_id=tariff_id
    ).first() is not None

    has_bill = Bill.query.filter_by(
        tariff_id=tariff_id
    ).first() is not None

    return has_meter or has_bill


@tariffs_bp.route(
    "/tariffs/edit/<int:tariff_id>/<int:rate_id>",
    methods=["GET", "POST"]
)
def edit_tariff(tariff_id, rate_id):

    tariff = Tariff.query.filter_by(
        tariff_id=tariff_id
    ).with_for_update().first_or_404()

    rate = TariffRate.query.filter_by(
        rate_id=rate_id,
        tariff_id=tariff_id
    ).with_for_update().first_or_404()

    if tariff_is_locked(tariff_id):
        db.session.rollback()
        return redirect(
            url_for("tariffs.tariffs", message="locked")
        )

    error = None

    if request.method == "POST":

        name = request.form.get("plan_name", "").strip()
        plan_type = request.form.get("type", "")
        price_text = request.form.get("price", "").strip()
        start_text = request.form.get("starts_at", "")
        end_text = request.form.get("ends_at", "")

        try:

            if not name:
                raise ValueError("Plan name is required.")

            if plan_type not in ("Std", "ToU"):
                raise ValueError("Invalid tariff type.")

            price = Decimal(price_text)

            if not price.is_finite() or price < 0:
                raise ValueError("Enter a valid price.")

            if price > Decimal("999999.999999"):
                raise ValueError("Price is too large.")

            if price.as_tuple().exponent < -6:
                raise ValueError("Use at most 6 decimal places.")

            try:
                start = datetime.strptime(
                    start_text, "%Y-%m-%dT%H:%M"
                ).replace(tzinfo=timezone.utc)

                end = None

                if end_text:
                    end = datetime.strptime(
                        end_text, "%Y-%m-%dT%H:%M"
                    ).replace(tzinfo=timezone.utc)

            except ValueError:
                raise ValueError("Enter valid dates and times.")

            if end and end <= start:
                raise ValueError(
                    "End date must be after start date."
                )

            if start.minute not in (0, 30) or (
                end and end.minute not in (0, 30)
            ):
                raise ValueError(
                    "Times must start at minute 00 or 30."
                )

            duplicate = Tariff.query.filter(
                func.lower(Tariff.plan_name) == name.lower(),
                Tariff.tariff_id != tariff_id
            ).first()

            if duplicate:
                raise ValueError(
                    "A tariff with this name already exists."
                )

            tariff.plan_name = name
            tariff.type = plan_type

            rate.price_per_kwh = price
            rate.starts_at = start
            rate.ends_at = end

            db.session.commit()

            return redirect(
                url_for("tariffs.tariffs", message="updated")
            )

        except InvalidOperation:
            db.session.rollback()
            error = "Please enter a valid price."

        except ValueError as exc:
            db.session.rollback()
            error = str(exc)

        except IntegrityError:
            db.session.rollback()
            error = (
                "Check for duplicate names or overlapping rates."
            )

    return render_template(
        "edit_tariff.html",
        tariff=tariff,
        rate=rate,
        error=error,
        utc=timezone.utc
    )


@tariffs_bp.route(
    "/tariffs/delete/<int:tariff_id>",
    methods=["POST"]
)
def delete_tariff(tariff_id):

    tariff = Tariff.query.filter_by(
        tariff_id=tariff_id
    ).with_for_update().first_or_404()

    if tariff_is_locked(tariff_id):
        db.session.rollback()

        return redirect(
            url_for("tariffs.tariffs", message="locked")
        )

    try:

        TariffRate.query.filter_by(
            tariff_id=tariff_id
        ).delete(synchronize_session=False)

        db.session.delete(tariff)
        db.session.commit()

        return redirect(
            url_for("tariffs.tariffs", message="deleted")
        )

    except IntegrityError:
        db.session.rollback()

        return redirect(
            url_for("tariffs.tariffs", message="locked")
        )


# Add a new electricity price to an existing tariff

@tariffs_bp.route(
    "/tariffs/rates/add",
    methods=["GET", "POST"]
)
def add_rate():

    error = None

    if request.method == "POST":

        try:

            tariff_id = request.form.get(
                "tariff_id", type=int
            )

            if not tariff_id:
                raise ValueError("Please select a tariff.")

            tariff = Tariff.query.filter_by(
                tariff_id=tariff_id
            ).with_for_update().first()

            if not tariff:
                raise ValueError("Tariff does not exist.")

            price = Decimal(
                request.form.get("price", "").strip()
            )

            if not price.is_finite() or price < 0:
                raise ValueError("Enter a valid price.")

            if price > Decimal("999999.999999"):
                raise ValueError("Price is too large.")

            if price.as_tuple().exponent < -6:
                raise ValueError(
                    "Maximum 6 decimal places allowed."
                )

            start_text = request.form.get("starts_at", "")
            end_text = request.form.get("ends_at", "")

            try:

                start = datetime.strptime(
                    start_text,
                    "%Y-%m-%dT%H:%M"
                ).replace(tzinfo=timezone.utc)

                end = None

                if end_text:
                    end = datetime.strptime(
                        end_text,
                        "%Y-%m-%dT%H:%M"
                    ).replace(tzinfo=timezone.utc)

            except ValueError:
                raise ValueError(
                    "Please enter valid dates and times."
                )

            if end and end <= start:
                raise ValueError(
                    "End date must be after start date."
                )

            if start.minute not in (0, 30) or (
                end and end.minute not in (0, 30)
            ):
                raise ValueError(
                    "Times must use 30-minute intervals."
                )

            # Protect existing billed periods

            billed = Bill.query.filter(
                Bill.tariff_id == tariff_id,
                Bill.period_end > start
            )

            if end:
                billed = billed.filter(
                    Bill.period_start < end
                )

            if billed.first():
                raise ValueError(
                    "This period contains existing bills."
                )

            # Find any existing rates that overlap

            rates = TariffRate.query.filter(
                TariffRate.tariff_id == tariff_id,
                or_(
                    TariffRate.ends_at.is_(None),
                    TariffRate.ends_at > start
                )
            )

            if end:
                rates = rates.filter(
                    TariffRate.starts_at < end
                )

            overlapping = rates.with_for_update().all()

            if overlapping:

                old = overlapping[0]

                can_replace = (
                    len(overlapping) == 1
                    and old.ends_at is None
                    and old.starts_at < start
                    and end is None
                    and start > datetime.now(timezone.utc)
                )

                if not can_replace:
                    raise ValueError(
                        "This pricing period overlaps an existing rate."
                    )

                if request.form.get("replace_rate") != "yes":
                    raise ValueError(
                        "Confirm replacement of the ongoing rate."
                    )

                # Preserve the old price until the new rate starts

                old.ends_at = start
                db.session.flush()

            rate = TariffRate(
                tariff_id=tariff_id,
                price_per_kwh=price,
                starts_at=start,
                ends_at=end
            )

            db.session.add(rate)
            db.session.commit()

            return redirect(
                url_for(
                    "tariffs.tariffs",
                    message="rate_added"
                )
            )

        except InvalidOperation:
            db.session.rollback()
            error = "Enter a valid electricity price."

        except ValueError as exc:
            db.session.rollback()
            error = str(exc)

        except IntegrityError:
            db.session.rollback()
            error = (
                "Could not save the rate. "
                "Check for overlapping pricing periods."
            )

    plans = Tariff.query.order_by(
        Tariff.plan_name
    ).all()

    return render_template(
        "add_rate.html",
        tariffs=plans,
        error=error
    )
