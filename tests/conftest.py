from datetime import date, timedelta
from unittest.mock import Mock

import pytest

from app import create_app
from database import Database
from services import LendingFacade, NotifierFactory


class FakeClock:
    """Controllable 'today' so late-return tests are deterministic."""

    def __init__(self, start=date(2026, 11, 29)):
        self.current = start

    def __call__(self):
        return self.current

    def advance(self, days):
        self.current += timedelta(days=days)


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def transports():
    """Mocked external senders (email gateway / SMS gateway)."""
    return {"email": Mock(name="email"), "sms": Mock(name="sms")}


@pytest.fixture
def db(tmp_path):
    return Database(str(tmp_path / "test.db"))


@pytest.fixture
def facade(db, clock, transports):
    return LendingFacade(db, today=clock, notifier_factory=NotifierFactory(transports))


@pytest.fixture
def client(tmp_path, clock, transports):
    app = create_app(str(tmp_path / "api.db"), today=clock,
                     notifier_factory=NotifierFactory(transports))
    app.testing = True
    return app.test_client()


@pytest.fixture
def seeded(facade):
    """One student, one teacher, one researcher and two equipment types."""
    return {
        "student": facade.users.create("Nipu", "nipu@ruet.ac.bd", "student", "01700000001"),
        "teacher": facade.users.create("Dr. Rahman", "rahman@ruet.ac.bd", "teacher"),
        "researcher": facade.users.create("Lina", "lina@ruet.ac.bd", "researcher"),
        "scope": facade.equipment.add("Oscilloscope", "electronics", 2),
        "board": facade.equipment.add("Arduino Uno", "embedded", 1),
    }
