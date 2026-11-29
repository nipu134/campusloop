"""Service-layer tests (TDD style: one behaviour per test)."""
from unittest.mock import MagicMock, Mock

import pytest

from services import (BusinessRuleError, EventBus, LendingFacade, NotFoundError,
                      NotificationService, UserService, ValidationError)


# ------------------------------------------------------------------ users
def test_create_user(facade):
    u = facade.users.create(" Nipu ", "NIPU@RUET.ac.bd", "student")
    assert u["name"] == "Nipu" and u["email"] == "nipu@ruet.ac.bd"


@pytest.mark.parametrize("name,email,role", [
    ("", "a@b.com", "student"), ("A", "bad-email", "student"), ("A", "a@b.com", "alien")])
def test_create_user_validation(facade, name, email, role):
    with pytest.raises(ValidationError):
        facade.users.create(name, email, role)


def test_duplicate_email_rejected(facade):
    facade.users.create("A", "a@b.com", "student")
    with pytest.raises(BusinessRuleError):
        facade.users.create("B", "a@b.com", "teacher")


def test_user_service_isolated_from_database_with_mock():
    db = Mock()
    db.query_one.return_value = None
    with pytest.raises(NotFoundError):
        UserService(db).get(5)
    db.query_one.assert_called_once()


# -------------------------------------------------------------- equipment
def test_add_equipment_sets_available_equal_total(facade):
    e = facade.equipment.add("Multimeter", "electronics", 4)
    assert e["total_qty"] == e["available_qty"] == 4


@pytest.mark.parametrize("qty", [0, -1, "3", True, None])
def test_add_equipment_quantity_validation(facade, qty):
    with pytest.raises(ValidationError):
        facade.equipment.add("X", "y", qty)


def test_filter_equipment_by_category(facade, seeded):
    assert [e["name"] for e in facade.equipment.list_all("embedded")] == ["Arduino Uno"]


# ------------------------------------------------------------------ loans
def test_borrow_reduces_stock_and_sets_due_date(facade, seeded):
    loan = facade.borrow(seeded["student"]["id"], seeded["scope"]["id"], 3)
    assert loan["due_on"] == "2026-12-02"
    assert facade.equipment.get(seeded["scope"]["id"])["available_qty"] == 1


def test_student_cannot_borrow_longer_than_seven_days(facade, seeded):
    with pytest.raises(BusinessRuleError):
        facade.borrow(seeded["student"]["id"], seeded["scope"]["id"], 8)


def test_researcher_may_borrow_thirty_days(facade, seeded):
    assert facade.borrow(seeded["researcher"]["id"], seeded["scope"]["id"], 30)


def test_out_of_stock_rejected(facade, seeded):
    facade.borrow(seeded["student"]["id"], seeded["board"]["id"], 1)
    with pytest.raises(BusinessRuleError):
        facade.borrow(seeded["teacher"]["id"], seeded["board"]["id"], 1)


def test_max_three_active_loans(facade, seeded):
    big = facade.equipment.add("Cable", "misc", 10)
    for _ in range(3):
        facade.borrow(seeded["student"]["id"], big["id"], 1)
    with pytest.raises(BusinessRuleError):
        facade.borrow(seeded["student"]["id"], big["id"], 1)


@pytest.mark.parametrize("days", [0, -1, "2", None])
def test_borrow_days_validation(facade, seeded, days):
    with pytest.raises(ValidationError):
        facade.borrow(seeded["student"]["id"], seeded["scope"]["id"], days)


def test_borrow_unknown_user_or_equipment(facade, seeded):
    with pytest.raises(NotFoundError):
        facade.borrow(999, seeded["scope"]["id"], 1)
    with pytest.raises(NotFoundError):
        facade.borrow(seeded["student"]["id"], 999, 1)


def test_on_time_return_has_no_fine_and_restores_stock(facade, seeded):
    loan = facade.borrow(seeded["student"]["id"], seeded["scope"]["id"], 3)
    done = facade.return_item(loan["id"])
    assert done["fine"] == 0 and done["returned_on"] == "2026-11-29"
    assert facade.equipment.get(seeded["scope"]["id"])["available_qty"] == 2


def test_late_return_applies_role_fine(facade, seeded, clock):
    loan = facade.borrow(seeded["student"]["id"], seeded["scope"]["id"], 3)
    clock.advance(7)  # 4 days late * 10 BDT
    assert facade.return_item(loan["id"])["fine"] == 40


def test_double_return_rejected(facade, seeded):
    loan = facade.borrow(seeded["student"]["id"], seeded["scope"]["id"], 1)
    facade.return_item(loan["id"])
    with pytest.raises(BusinessRuleError):
        facade.return_item(loan["id"])


def test_overdue_listing(facade, seeded, clock):
    facade.borrow(seeded["student"]["id"], seeded["scope"]["id"], 1)
    assert facade.loans.list_all("overdue") == []
    clock.advance(2)
    assert len(facade.loans.list_all("overdue")) == 1


def test_invalid_status_filter(facade):
    with pytest.raises(ValidationError):
        facade.loans.list_all("lost")


# ---------------------------------------------------------- notifications
def test_notification_service_uses_factory_mock():
    users, db, factory = MagicMock(), MagicMock(), MagicMock()
    users.get.return_value = {"email": "a@b.com", "phone": ""}
    NotificationService(db, users, factory).notify(1, "hi", "email")
    factory.create.assert_called_once_with("email")
    factory.create.return_value.send.assert_called_once_with("a@b.com", "hi")
    db.execute.assert_called_once()


def test_sms_requires_phone(facade, seeded):
    with pytest.raises(ValidationError):
        facade.notifications.notify(seeded["teacher"]["id"], "hi", "sms")


def test_sms_goes_to_phone(facade, seeded, transports):
    facade.notifications.notify(seeded["student"]["id"], "hi", "sms")
    transports["sms"].assert_called_once_with("01700000001", "hi")


def test_borrow_publishes_event_and_stores_notification(db, clock, transports):
    from services import NotifierFactory
    bus, spy = EventBus(), Mock()
    bus.subscribe("loan.created", spy)
    f = LendingFacade(db, today=clock, bus=bus, notifier_factory=NotifierFactory(transports))
    u = f.users.create("A", "a@b.com", "student")
    e = f.equipment.add("Scope", "electronics", 1)
    loan = f.borrow(u["id"], e["id"], 2)
    spy.assert_called_once_with(loan)
    assert "Due on 2026-12-01" in f.notifications.list_for_user(u["id"])[0]["message"]


def test_late_return_sends_email_fine_notice(facade, seeded, clock, transports):
    loan = facade.borrow(seeded["student"]["id"], seeded["scope"]["id"], 1)
    clock.advance(3)  # 2 days late -> 20 BDT
    facade.return_item(loan["id"])
    transports["email"].assert_called_once()
    assert "20 BDT" in transports["email"].call_args[0][1]


def test_notification_failure_does_not_break_borrow(db, clock):
    from services import NotifierFactory
    boom = Mock(side_effect=RuntimeError("gateway down"))
    f = LendingFacade(db, today=clock, notifier_factory=NotifierFactory({"in_app": boom}))
    u = f.users.create("A", "a@b.com", "student")
    e = f.equipment.add("Scope", "electronics", 1)
    assert f.borrow(u["id"], e["id"], 1)["id"] == 1


# ---------------------------------------------------------------- reports
def test_summary(facade, seeded, clock):
    loan = facade.borrow(seeded["student"]["id"], seeded["scope"]["id"], 1)
    facade.borrow(seeded["teacher"]["id"], seeded["scope"]["id"], 1)
    clock.advance(3)
    facade.return_item(loan["id"])  # 2 days late -> 20
    s = facade.reports.summary()
    assert s["users"] == 3 and s["equipment_types"] == 2
    assert s["active_loans"] == 1 and s["overdue_loans"] == 1
    assert s["total_fines"] == 20
    assert s["top_equipment"][0] == {"name": "Oscilloscope", "times": 2}
