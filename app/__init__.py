from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from sqlalchemy import text
from config import Config

db = SQLAlchemy()
migrate = Migrate()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)

    @app.route("/")
    def home():
        from app.routes.dashboard import get_dashboard_data

        data = get_dashboard_data()

        meters = db.session.execute(text("""
            SELECT m.serial_number,
                   SUM(r.energy_kwh) AS consumption
            FROM meter m
            JOIN reading r ON m.meter_id = r.meter_id
            GROUP BY m.serial_number
            ORDER BY m.serial_number
        """)).mappings().all()

        bills = db.session.execute(text("""
            SELECT h.contact_name,
                   m.serial_number,
                   t.plan_name,
                   b.total_kwh,
                   b.total_amount,
                   b.status
            FROM bill b
            JOIN meter m ON b.meter_id = m.meter_id
            JOIN household h
                ON m.household_id = h.household_id
            JOIN tariff t
                ON b.tariff_id = t.tariff_id
            ORDER BY b.issued_on DESC, m.serial_number
            LIMIT 10
        """)).mappings().all()

        return render_template(
            "index.html",
            data=data,
            meters=meters,
            bills=bills
        )

    @app.route("/test-db")
    def test_db():
        result = db.session.execute(
            text("SELECT current_database()")
        )
        return "Database connected successfully: " + result.scalar()

    from app.routes.households import households_bp
    app.register_blueprint(households_bp)

    from app.routes.meters import meters_bp
    app.register_blueprint(meters_bp)

    from app.routes.readings import readings_bp
    app.register_blueprint(readings_bp)

    from app.routes.tariffs import tariffs_bp
    app.register_blueprint(tariffs_bp)

    from app.routes.bills import bills_bp
    app.register_blueprint(bills_bp)

    from app.routes.reports import reports_bp
    app.register_blueprint(reports_bp)

    from app.routes.ai_assistant import ai_bp
    app.register_blueprint(ai_bp)

    from app.monitoring import init_monitoring
    init_monitoring(app, db)
    return app

from app import models





