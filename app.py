"""CampusLoop - Flask REST API and web UI for campus lab equipment lending."""
import os
from datetime import date

from flask import Flask, jsonify, render_template, request, send_file

from database import Database
from services import (BusinessRuleError, LendingFacade, NotFoundError,
                      ValidationError)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DOCS_HTML = """<!doctype html><html><head><title>CampusLoop API</title>
<link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5.17.14/swagger-ui.css"></head>
<body><div id="ui"></div>
<script src="https://unpkg.com/swagger-ui-dist@5.17.14/swagger-ui-bundle.js"></script>
<script>SwaggerUIBundle({url: '/openapi.yaml', dom_id: '#ui'});</script></body></html>"""


def create_app(db_path=None, today=None, notifier_factory=None):
    app = Flask(__name__)
    facade = LendingFacade(Database(db_path), today=today or date.today,
                           notifier_factory=notifier_factory)
    app.config["FACADE"] = facade

    def body():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValidationError("JSON object body required")
        return data

    @app.errorhandler(ValidationError)
    def _bad(e):
        return jsonify(error=str(e)), 400

    @app.errorhandler(NotFoundError)
    def _missing(e):
        return jsonify(error=str(e)), 404

    @app.errorhandler(BusinessRuleError)
    def _conflict(e):
        return jsonify(error=str(e)), 409

    # ---- pages and docs
    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/docs")
    def docs():
        return DOCS_HTML

    @app.get("/openapi.yaml")
    def openapi():
        return send_file(os.path.join(BASE_DIR, "openapi.yaml"), mimetype="application/yaml")

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    # ---- users
    @app.get("/api/users")
    def list_users():
        return jsonify(facade.users.list_all())

    @app.post("/api/users")
    def create_user():
        d = body()
        user = facade.users.create(d.get("name"), d.get("email"), d.get("role"), d.get("phone", ""))
        return jsonify(user), 201

    @app.get("/api/users/<int:user_id>")
    def get_user(user_id):
        return jsonify(facade.users.get(user_id))

    @app.get("/api/users/<int:user_id>/notifications")
    def user_notifications(user_id):
        return jsonify(facade.notifications.list_for_user(user_id))

    # ---- equipment
    @app.get("/api/equipment")
    def list_equipment():
        q = request.args.get("q")
        if q:
            return jsonify(facade.equipment.search(q))
        return jsonify(facade.equipment.list_all(request.args.get("category")))

    @app.post("/api/equipment")
    def add_equipment():
        d = body()
        item = facade.equipment.add(d.get("name"), d.get("category"), d.get("quantity"))
        return jsonify(item), 201

    @app.get("/api/equipment/<int:equipment_id>")
    def get_equipment(equipment_id):
        return jsonify(facade.equipment.get(equipment_id))

    # ---- loans
    @app.get("/api/loans")
    def list_loans():
        return jsonify(facade.loans.list_all(request.args.get("status")))

    @app.post("/api/loans")
    def borrow():
        d = body()
        loan = facade.borrow(d.get("user_id"), d.get("equipment_id"), d.get("days"))
        return jsonify(loan), 201

    @app.post("/api/loans/<int:loan_id>/return")
    def give_back(loan_id):
        return jsonify(facade.return_item(loan_id))

    # ---- reports
    @app.get("/api/reports/summary")
    def summary():
        return jsonify(facade.reports.summary())

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=True)
