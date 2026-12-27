
from flask import Blueprint, render_template, Response, abort, request
from sqlalchemy import text
from app import db
import csv
import io
import json

reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/reports")
def reports():

    consumption = db.session.execute(text('''
        SELECT
            h.household_id,
            h.contact_name,
            COUNT(r.reading_id) AS readings,
            COALESCE(SUM(r.energy_kwh), 0) AS total_kwh,
            COALESCE(AVG(r.energy_kwh), 0) AS average_kwh
        FROM household h
        LEFT JOIN meter m
            ON h.household_id = m.household_id
        LEFT JOIN reading r
            ON m.meter_id = r.meter_id
        GROUP BY h.household_id, h.contact_name
        ORDER BY total_kwh DESC
    ''')).mappings().all()

    revenue = db.session.execute(text('''
        SELECT
            t.tariff_id,
            t.plan_name,
            COUNT(b.bill_id) AS bills,
            COALESCE(SUM(b.total_amount), 0) AS billed,
            COALESCE(SUM(
                CASE WHEN b.status = 'paid'
                THEN b.total_amount ELSE 0 END
            ), 0) AS collected
        FROM bill b
        RIGHT JOIN tariff t
            ON b.tariff_id = t.tariff_id
        GROUP BY t.tariff_id, t.plan_name
        ORDER BY billed DESC
    ''')).mappings().all()

    high_usage = db.session.execute(text('''
        SELECT
            m.serial_number,
            h.contact_name,
            SUM(r.energy_kwh) AS total_kwh
        FROM reading r
        INNER JOIN meter m
            ON r.meter_id = m.meter_id
        INNER JOIN household h
            ON m.household_id = h.household_id
        WHERE r.energy_kwh >= 0
        GROUP BY m.meter_id, m.serial_number, h.contact_name
        HAVING SUM(r.energy_kwh) > 50
        ORDER BY total_kwh DESC
    ''')).mappings().all()

    summary = db.session.execute(text('''
        SELECT
            COUNT(*) AS total_readings,
            COALESCE(SUM(energy_kwh), 0) AS total_kwh,
            COALESCE(AVG(energy_kwh), 0) AS average_kwh
        FROM reading
    ''')).mappings().one()

    payments = db.session.execute(text('''
        SELECT
            COUNT(*) AS total_bills,
            COUNT(*) FILTER (
                WHERE status = 'paid'
            ) AS paid_bills,
            COUNT(*) FILTER (
                WHERE status = 'issued'
            ) AS unpaid_bills,
            COALESCE(SUM(total_amount), 0) AS total_amount,
            COALESCE(SUM(total_amount) FILTER (
                WHERE status = 'paid'
            ), 0) AS collected,
            COALESCE(SUM(total_amount) FILTER (
                WHERE status = 'issued'
            ), 0) AS outstanding
        FROM bill
    ''')).mappings().one()

    maximum = max(
        (float(row["total_kwh"]) for row in consumption),
        default=0
    ) or 1

    return render_template(
        "reports.html",
        consumption=consumption,
        revenue=revenue,
        high_usage=high_usage,
        summary=summary,
        payments=payments,
        maximum=maximum,
        tables=EXPORT_TABLES
    )


EXPORT_TABLES = {
    "household": "household_id",
    "meter": "meter_id",
    "reading": "reading_id",
    "tariff": "tariff_id",
    "tariff_rate": "rate_id",
    "bill": "bill_id"
}


@reports_bp.route("/reports/export/<table>/<file_type>")
def export_table(table, file_type):

    # Local Docker publishes this app on 127.0.0.1:5050 only.
    # Flask can see the Docker bridge instead of the Windows loopback address.
    if request.remote_addr not in ("127.0.0.1", "::1"):
        import hashlib
        import hmac
        import os

        expected = os.environ.get("GRIDWATCH_EXPORT_DIGEST", "")
        if not expected or request.host.lower() not in ("localhost:5050", "127.0.0.1:5050"):
            abort(403)
        auth = request.authorization
        if not (auth and auth.type == "basic" and auth.username == "gridwatch"
                and hmac.compare_digest(
                    hashlib.sha256((auth.password or "").encode()).hexdigest(), expected)):
            return Response("Local export login required", status=401, headers={
                "WWW-Authenticate": 'Basic realm="GridWatch exports"',
                "Cache-Control": "no-store",
            })

    if table not in EXPORT_TABLES:
        abort(404)

    if file_type not in ("csv", "json"):
        abort(404)

    primary_key = EXPORT_TABLES[table]

    result = db.session.execute(
        text(f"SELECT * FROM {table} ORDER BY {primary_key}")
    )

    columns = list(result.keys())
    rows = [dict(row) for row in result.mappings()]

    if file_type == "csv":

        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=columns)

        writer.writeheader()
        writer.writerows(rows)

        data = output.getvalue()
        mime = "text/csv"

    else:

        data = json.dumps(
            rows,
            default=str,
            indent=4,
            ensure_ascii=False
        )

        mime = "application/json"

    return Response(
        data,
        mimetype=mime,
        headers={
            "Content-Disposition":
                f"attachment; filename=gridwatch_{table}.{file_type}",
            "Cache-Control": "no-store"
        }
    )
