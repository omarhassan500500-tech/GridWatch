from app import db
from app.models import Household, Meter, Reading, Bill
from sqlalchemy import func


def get_dashboard_data():

    total_households = Household.query.count()

    total_meters = Meter.query.count()

    active_meters = Meter.query.filter_by(
        status="active"
    ).count()

    total_readings = Reading.query.count()

    total_bills = Bill.query.count()

    total_consumption = db.session.query(
        func.sum(Reading.energy_kwh)
    ).scalar() or 0

    total_billing = db.session.query(
        func.sum(Bill.total_amount)
    ).scalar() or 0

    unpaid_bills = Bill.query.filter_by(
        status="issued"
    ).count()

    return {
        "total_households": total_households,
        "total_meters": total_meters,
        "active_meters": active_meters,
        "total_readings": total_readings,
        "total_bills": total_bills,
        "total_consumption": round(total_consumption, 3),
        "total_billing": round(total_billing, 2),
        "unpaid_bills": unpaid_bills
    }
