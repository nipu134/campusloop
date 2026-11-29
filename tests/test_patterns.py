"""Observer and Factory patterns, tested with mocks (no real email/SMS)."""
import logging
from unittest.mock import Mock

import pytest

from services import (EmailNotifier, EventBus, InAppNotifier, NotifierFactory,
                      SMSNotifier, ValidationError)


def test_observer_notifies_all_subscribers():
    bus, a, b = EventBus(), Mock(), Mock()
    bus.subscribe("x", a)
    bus.subscribe("x", b)
    bus.publish("x", {"id": 1})
    a.assert_called_once_with({"id": 1})
    b.assert_called_once_with({"id": 1})


def test_observer_ignores_other_events():
    bus, handler = EventBus(), Mock()
    bus.subscribe("x", handler)
    bus.publish("y", {})
    handler.assert_not_called()


def test_failing_observer_does_not_stop_others():
    bus, good = EventBus(), Mock()
    bus.subscribe("x", Mock(side_effect=RuntimeError("boom")))
    bus.subscribe("x", good)
    bus.publish("x", 1)
    good.assert_called_once_with(1)


@pytest.mark.parametrize("channel,cls", [
    ("email", EmailNotifier), ("sms", SMSNotifier), ("in_app", InAppNotifier)])
def test_factory_builds_right_notifier(channel, cls):
    assert isinstance(NotifierFactory().create(channel), cls)


def test_factory_rejects_unknown_channel():
    with pytest.raises(ValidationError):
        NotifierFactory().create("pigeon")


def test_notifier_uses_injected_transport():
    transport = Mock()
    NotifierFactory({"email": transport}).create("email").send("a@b.c", "hello")
    transport.assert_called_once_with("a@b.c", "hello")


def test_default_transport_logs(caplog):
    with caplog.at_level(logging.INFO, logger="campusloop"):
        NotifierFactory().create("in_app").send("a@b.c", "hello")
    assert "hello" in caplog.text
