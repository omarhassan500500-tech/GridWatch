from flask import Blueprint, render_template, request, redirect, url_for
from app import db
from app.models import Household, Meter

households_bp = Blueprint("households", __name__)


# Display and search households
@households_bp.route("/households")
def households():

    search = request.args.get("search", "").strip()

    query = Household.query

    if search:
        query = query.filter(
            db.or_(
                Household.contact_name.ilike(f"%{search}%"),
                Household.address.ilike(f"%{search}%"),
                Household.email.ilike(f"%{search}%"),
                Household.phone.ilike(f"%{search}%")
            )
        )

    customers = query.order_by(
        Household.household_id
    ).all()

    return render_template(
        "households.html",
        customers=customers,
        search=search
    )


# Add a new household
@households_bp.route("/households/add", methods=["GET", "POST"])
def add_household():

    error = None

    if request.method == "POST":

        name = request.form.get("contact_name", "").strip()
        address = request.form.get("address", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()

        if not name or not address:
            error = "Customer name and address are required."

        elif email and ("@" not in email or " " in email):
            error = "Please enter a valid email address."

        elif phone and not phone.isdigit():
            error = "Phone number must contain digits only."

        else:
            customer = Household(
                contact_name=name,
                address=address,
                email=email or None,
                phone=phone or None
            )

            try:
                db.session.add(customer)
                db.session.commit()

                return redirect(url_for("households.households"))

            except Exception:
                db.session.rollback()
                error = "Unable to save customer. Please try again."

    return render_template("add_household.html", error=error)


# Edit an existing household
@households_bp.route("/households/edit/<int:id>", methods=["GET", "POST"])
def edit_household(id):

    customer = db.get_or_404(Household, id)
    error = None

    if request.method == "POST":

        name = request.form.get("contact_name", "").strip()
        address = request.form.get("address", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()

        if not name or not address:
            error = "Customer name and address are required."

        elif email and ("@" not in email or " " in email):
            error = "Please enter a valid email address."

        elif phone and not phone.isdigit():
            error = "Phone number must contain digits only."

        else:
            customer.contact_name = name
            customer.address = address
            customer.email = email or None
            customer.phone = phone or None

            try:
                db.session.commit()
                return redirect(url_for("households.households"))

            except Exception:
                db.session.rollback()
                error = "Unable to update customer."

    return render_template(
        "edit_household.html",
        customer=customer,
        error=error
    )


# Delete a customer
@households_bp.route("/households/delete/<int:id>", methods=["POST"])
def delete_household(id):

    customer = db.get_or_404(Household, id)

    linked_meter = Meter.query.filter_by(
        household_id=id
    ).first()

    if linked_meter:
        return redirect(
            url_for("households.households", message="linked")
        )

    try:
        db.session.delete(customer)
        db.session.commit()

        return redirect(
            url_for("households.households", message="deleted")
        )

    except Exception:
        db.session.rollback()

        return redirect(
            url_for("households.households", message="error")
        )
