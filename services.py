"""Business logic for CampusLoop.

Design patterns used:
  * Strategy  (behavioral) - FinePolicy and its role-specific subclasses
  * Observer  (behavioral) - EventBus publishes loan events to subscribers
  * Factory   (creational) - NotifierFactory builds email / sms / in-app notifiers
  * Facade    (structural) - LendingFacade gives the API one simple entry point
"""
import logging
import sqlite3
from collections import defaultdict
from datetime import date, timedelta

log = logging.getLogger("campusloop")

ROLES = ("student", "teacher", "researcher")


# ---------------------------------------------------------------- errors
class CampusLoopError(Exception):
    pass


class ValidationError(CampusLoopError):
    pass


class NotFoundError(CampusLoopError):
    pass


class BusinessRuleError(CampusLoopError):
    pass


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} is required")
    return value.strip()


def _positive_int(value, field):
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValidationError(f"{field} must be a positive integer")
    return value


# ------------------------------------------------- Strategy: fine policies
class FinePolicy:
    """Strategy interface: how long a role may borrow and what late return costs."""
    role = None
    max_days = 7

    def calculate(self, days_late):
        raise NotImplementedError


class StudentFinePolicy(FinePolicy):
    role, max_days, rate = "student", 7, 10

    def calculate(self, days_late):
        return float(max(0, days_late) * self.rate)


class TeacherFinePolicy(FinePolicy):
    role, max_days, rate, grace = "teacher", 14, 5, 3

    def calculate(self, days_late):
        return float(max(0, days_late - self.grace) * self.rate)


class ResearcherFinePolicy(FinePolicy):
    role, max_days, rate, cap = "researcher", 30, 7, 500

    def calculate(self, days_late):
        return float(min(self.cap, max(0, days_late) * self.rate))


_POLICIES = {p.role: p for p in (StudentFinePolicy, TeacherFinePolicy, ResearcherFinePolicy)}


def get_fine_policy(role):
    try:
        return _POLICIES[role]()
    except KeyError:
        raise ValidationError(f"unknown role: {role}")


# -------------------------------------------------- Observer: event bus
class EventBus:
    """Subject. Handlers never break the publisher: errors are logged, not raised."""

    def __init__(self):
        self._handlers = defaultdict(list)

    def subscribe(self, event, handler):
        self._handlers[event].append(handler)

    def publish(self, event, payload):
        for handler in list(self._handlers[event]):
            try:
                handler(payload)
            except Exception:  # noqa: BLE001 - observers must not break the loan flow
                log.exception("handler failed for event %s", event)


# ------------------------------------------- Factory: notification channels
def _log_transport(recipient, message):
    log.info("notify %s: %s", recipient, message)


class Notifier:
    channel = None

    def __init__(self, transport=None):
        self.transport = transport or _log_transport

    def send(self, recipient, message):
        self.transport(recipient, message)


class EmailNotifier(Notifier):
    channel = "email"


class SMSNotifier(Notifier):
    channel = "sms"


class InAppNotifier(Notifier):
    channel = "in_app"


class NotifierFactory:
    _registry = {c.channel: c for c in (EmailNotifier, SMSNotifier, InAppNotifier)}

    def __init__(self, transports=None):
        self.transports = transports or {}

    def create(self, channel):
        try:
            cls = self._registry[channel]
        except KeyError:
            raise ValidationError(f"unknown notification channel: {channel}")
        return cls(self.transports.get(channel))


# ---------------------------------------------------------- Module: users
class UserService:
    def __init__(self, db):
        self.db = db

    def create(self, name, email, role, phone=""):
        name = _text(name, "name")
        email = _text(email, "email").lower()
        if "@" not in email or "." not in email.split("@")[-1]:
            raise ValidationError("email is not valid")
        if role not in ROLES:
            raise ValidationError(f"role must be one of {', '.join(ROLES)}")
        phone = (phone or "").strip()
        try:
            uid = self.db.execute(
                "INSERT INTO users (name, email, role, phone) VALUES (?, ?, ?, ?)",
                (name, email, role, phone),
            )
        except sqlite3.IntegrityError:
            raise BusinessRuleError("email already registered")
        return self.get(uid)

    def get(self, user_id):
        row = self.db.query_one("SELECT * FROM users WHERE id = ?", (user_id,))
        if row is None:
            raise NotFoundError(f"user {user_id} not found")
        return row

    def list_all(self):
        return self.db.query("SELECT * FROM users ORDER BY id")


# ------------------------------------------------------ Module: equipment
class EquipmentService:
    def __init__(self, db):
        self.db = db

    def add(self, name, category, quantity):
        name = _text(name, "name")
        category = _text(category, "category")
        quantity = _positive_int(quantity, "quantity")
        eid = self.db.execute(
            "INSERT INTO equipment (name, category, total_qty, available_qty) VALUES (?, ?, ?, ?)",
            (name, category, quantity, quantity),
        )
        return self.get(eid)

    def get(self, equipment_id):
        row = self.db.query_one("SELECT * FROM equipment WHERE id = ?", (equipment_id,))
        if row is None:
            raise NotFoundError(f"equipment {equipment_id} not found")
        return row

    def list_all(self, category=None):
        if category:
            return self.db.query(
                "SELECT * FROM equipment WHERE category = ? ORDER BY id", (category,))
        return self.db.query("SELECT * FROM equipment ORDER BY id")
    
    def search(self, text):
        text = _text(text, "search text")
        return self.db.query(
            "SELECT * FROM equipment WHERE LOWER(name) LIKE ? ORDER BY id",
            (f"%{text.lower()}%",))

    

# ------------------------------------------------ Module: loans and fines
class LoanService:
    MAX_ACTIVE_LOANS = 3
    _SELECT = (
        "SELECT l.*, u.name AS user_name, e.name AS equipment_name "
        "FROM loans l JOIN users u ON u.id = l.user_id "
        "JOIN equipment e ON e.id = l.equipment_id "
    )

    def __init__(self, db, users, equipment, today=date.today):
        self.db, self.users, self.equipment, self.today = db, users, equipment, today

    def create(self, user_id, equipment_id, days):
        user_id = _positive_int(user_id, "user_id")
        equipment_id = _positive_int(equipment_id, "equipment_id")
        days = _positive_int(days, "days")
        user = self.users.get(user_id)
        item = self.equipment.get(equipment_id)
        policy = get_fine_policy(user["role"])
        if days > policy.max_days:
            raise BusinessRuleError(f"a {user['role']} may borrow for at most {policy.max_days} days")
        if item["available_qty"] < 1:
            raise BusinessRuleError(f"{item['name']} is out of stock")
        active = self.db.query_one(
            "SELECT COUNT(*) AS n FROM loans WHERE user_id = ? AND returned_on IS NULL", (user_id,))
        if active["n"] >= self.MAX_ACTIVE_LOANS:
            raise BusinessRuleError(f"user already has {self.MAX_ACTIVE_LOANS} active loans")
        borrowed = self.today()
        due = borrowed + timedelta(days=days)
        ids = self.db.run_transaction([
            ("INSERT INTO loans (user_id, equipment_id, borrowed_on, due_on) VALUES (?, ?, ?, ?)",
             (user_id, equipment_id, borrowed.isoformat(), due.isoformat())),
            ("UPDATE equipment SET available_qty = available_qty - 1 WHERE id = ?", (equipment_id,)),
        ])
        return self.get(ids[0])

    def get(self, loan_id):
        row = self.db.query_one(self._SELECT + "WHERE l.id = ?", (loan_id,))
        if row is None:
            raise NotFoundError(f"loan {loan_id} not found")
        return row

    def list_all(self, status=None):
        if status is None:
            return self.db.query(self._SELECT + "ORDER BY l.id")
        if status == "active":
            return self.db.query(self._SELECT + "WHERE l.returned_on IS NULL ORDER BY l.id")
        if status == "returned":
            return self.db.query(self._SELECT + "WHERE l.returned_on IS NOT NULL ORDER BY l.id")
        if status == "overdue":
            return self.db.query(
                self._SELECT + "WHERE l.returned_on IS NULL AND l.due_on < ? ORDER BY l.id",
                (self.today().isoformat(),))
        raise ValidationError("status must be active, overdue or returned")

    def return_loan(self, loan_id):
        loan = self.get(loan_id)
        if loan["returned_on"] is not None:
            raise BusinessRuleError("loan already returned")
        user = self.users.get(loan["user_id"])
        returned = self.today()
        days_late = (returned - date.fromisoformat(loan["due_on"])).days
        fine = get_fine_policy(user["role"]).calculate(days_late)
        self.db.run_transaction([
            ("UPDATE loans SET returned_on = ?, fine = ? WHERE id = ?",
             (returned.isoformat(), fine, loan_id)),
            ("UPDATE equipment SET available_qty = available_qty + 1 WHERE id = ?",
             (loan["equipment_id"],)),
        ])
        return self.get(loan_id)


# --------------------------------------------------- Module: notifications
class NotificationService:
    def __init__(self, db, users, factory, today=date.today):
        self.db, self.users, self.factory, self.today = db, users, factory, today

    def notify(self, user_id, message, channel="in_app"):
        user = self.users.get(user_id)
        recipient = user["phone"] if channel == "sms" else user["email"]
        if channel == "sms" and not recipient:
            raise ValidationError("user has no phone number for sms")
        self.factory.create(channel).send(recipient, message)
        self.db.execute(
            "INSERT INTO notifications (user_id, channel, message, created_on) VALUES (?, ?, ?, ?)",
            (user_id, channel, message, self.today().isoformat()))

    def list_for_user(self, user_id):
        self.users.get(user_id)
        return self.db.query(
            "SELECT * FROM notifications WHERE user_id = ? ORDER BY id", (user_id,))


# ------------------------------------------------------- Module: reports
class ReportService:
    def __init__(self, db, loans):
        self.db, self.loans = db, loans

    def summary(self):
        count = lambda sql: self.db.query_one(sql)["n"]  # noqa: E731
        top = self.db.query(
            "SELECT e.name AS name, COUNT(*) AS times FROM loans l "
            "JOIN equipment e ON e.id = l.equipment_id "
            "GROUP BY e.id ORDER BY times DESC, e.name LIMIT 5")
        return {
            "users": count("SELECT COUNT(*) AS n FROM users"),
            "equipment_types": count("SELECT COUNT(*) AS n FROM equipment"),
            "active_loans": count("SELECT COUNT(*) AS n FROM loans WHERE returned_on IS NULL"),
            "overdue_loans": len(self.loans.list_all("overdue")),
            "total_fines": self.db.query_one(
                "SELECT COALESCE(SUM(fine), 0) AS n FROM loans")["n"],
            "top_equipment": top,
        }


# ------------------------------------------------------ Facade: one entry
class LendingFacade:
    """Structural Facade: the API talks to this class only; it wires the services
    together and connects the Observer (EventBus) to notifications."""

    def __init__(self, db, today=date.today, bus=None, notifier_factory=None):
        self.today = today
        self.bus = bus or EventBus()
        self.users = UserService(db)
        self.equipment = EquipmentService(db)
        self.loans = LoanService(db, self.users, self.equipment, today)
        self.notifications = NotificationService(
            db, self.users, notifier_factory or NotifierFactory(), today)
        self.reports = ReportService(db, self.loans)
        self.bus.subscribe("loan.created", self._on_loan_created)
        self.bus.subscribe("loan.returned", self._on_loan_returned)

    def borrow(self, user_id, equipment_id, days):
        loan = self.loans.create(user_id, equipment_id, days)
        self.bus.publish("loan.created", loan)
        return loan

    def return_item(self, loan_id):
        loan = self.loans.return_loan(loan_id)
        self.bus.publish("loan.returned", loan)
        return loan

    def _on_loan_created(self, loan):
        self.notifications.notify(
            loan["user_id"],
            f"You borrowed {loan['equipment_name']}. Due on {loan['due_on']}.")

    def _on_loan_returned(self, loan):
        if loan["fine"] > 0:
            self.notifications.notify(
                loan["user_id"],
                f"{loan['equipment_name']} returned late. Fine: {loan['fine']:.0f} BDT.",
                channel="email")
        else:
            self.notifications.notify(
                loan["user_id"], f"{loan['equipment_name']} returned on time. Thank you.")
