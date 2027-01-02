"""RED contract tests for the local OfficeHub simulator.

These tests encode only the README contract and do not modify production code.
They are expected to fail until officehub.py is fixed.

Contract references (README.md):
- line 16: role-based access, PermissionError, state must not change
- line 17: title is stripped, 1-120 chars, otherwise ValueError
- line 18: events only with verified=True, duplicate event_id is a no-op
- line 19: max 5 attempts per user per minute, independent counters
- line 20: audit stores only actor name and action
"""
from copy import deepcopy

import pytest

from officehub import Actor, Portal

ANNA = Actor("anna", "employee")
BORIS = Actor("boris", "employee")
OLGA = Actor("olga", "operator")
IVAN = Actor("ivan", "operator")
ADMIN = Actor("admin", "admin")


@pytest.fixture()
def portal():
    """Fresh simulator per test so every case stays isolated."""
    return Portal()


def snapshot(portal):
    """Full copy of mutable simulator state for before/after comparisons."""
    return {
        "tickets": deepcopy(portal.tickets),
        "events": list(portal.events),
        "audit": deepcopy(portal.audit),
        "attempts": dict(portal.attempts),
    }


def attempt(call):
    """Run an action and return the exception it raised, or None."""
    try:
        call()
    except Exception as exc:  # noqa: BLE001 - type is asserted by the caller
        return exc
    return None


# ---------------------------------------------------------------------------
# Access control (README.md:16)
# ---------------------------------------------------------------------------

def test_employee_cannot_read_foreign_ticket(portal):
    before = snapshot(portal)
    error = attempt(lambda: portal.read_ticket(ANNA, 2))
    assert isinstance(error, PermissionError), (
        f"foreign read must raise PermissionError, got {error!r}"
    )
    assert portal.tickets == before["tickets"]


def test_operator_cannot_read_unassigned_ticket(portal):
    # Ticket 1 is assigned to olga, ivan must not see it.
    before = snapshot(portal)
    error = attempt(lambda: portal.read_ticket(IVAN, 1))
    assert isinstance(error, PermissionError), (
        f"unassigned read must raise PermissionError, got {error!r}"
    )
    assert portal.tickets == before["tickets"]


def test_operator_cannot_close_unassigned_ticket(portal):
    # Ticket 1 is assigned to olga, ivan must not close it.
    before = snapshot(portal)
    error = attempt(lambda: portal.close_ticket(IVAN, 1))
    assert portal.tickets == before["tickets"], (
        "unauthorized close changed ticket state"
    )
    assert isinstance(error, PermissionError), (
        f"unassigned close must raise PermissionError, got {error!r}"
    )


def test_employee_close_is_denied_without_state_change(portal):
    before = snapshot(portal)
    with pytest.raises(PermissionError):
        portal.close_ticket(ANNA, 1)
    assert portal.tickets == before["tickets"]


def test_list_tickets_returns_copies(portal):
    before = snapshot(portal)
    visible = portal.list_tickets(ANNA)
    visible[0]["status"] = "closed"
    visible[0]["owner"] = "boris"
    assert portal.tickets == before["tickets"], (
        "list_tickets leaked mutable internal dicts into caller state"
    )


# ---------------------------------------------------------------------------
# Title validation (README.md:17)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "title",
    [
        pytest.param("", id="empty"),
        pytest.param("   ", id="spaces"),
        pytest.param("\t\n ", id="tabs-and-newline"),
    ],
)
def test_create_ticket_rejects_blank_title(portal, title):
    before = snapshot(portal)
    error = attempt(lambda: portal.create_ticket(ANNA, title))
    assert portal.tickets == before["tickets"], (
        f"blank title {title!r} created a ticket"
    )
    assert isinstance(error, ValueError), (
        f"blank title {title!r} must raise ValueError, got {error!r}"
    )


def test_create_ticket_rejects_title_longer_than_120(portal):
    before = snapshot(portal)
    error = attempt(lambda: portal.create_ticket(ANNA, "x" * 121))
    assert portal.tickets == before["tickets"], (
        "title longer than 120 chars created a ticket"
    )
    assert isinstance(error, ValueError), (
        f"title longer than 120 chars must raise ValueError, got {error!r}"
    )


def test_create_ticket_accepts_exactly_120_chars(portal):
    title = "x" * 120
    ticket_id = portal.create_ticket(ANNA, title)
    assert portal.tickets[ticket_id]["title"] == title


def test_create_ticket_stores_stripped_title(portal):
    ticket_id = portal.create_ticket(ANNA, "  Laptop  ")
    assert portal.tickets[ticket_id]["title"] == "Laptop", (
        "title was not stripped before storing"
    )


# ---------------------------------------------------------------------------
# Integration events (README.md:18)
# ---------------------------------------------------------------------------

def test_duplicate_event_id_is_idempotent(portal):
    portal.accept_event("evt-1", True)
    before = snapshot(portal)
    portal.accept_event("evt-1", True)
    assert portal.events == before["events"], (
        "duplicate event_id appended a second event"
    )
    assert portal.events == ["evt-1"]


@pytest.mark.parametrize(
    "verified",
    [
        pytest.param("false", id="string-false"),
        pytest.param(1, id="int-one"),
        pytest.param("signed", id="string-signed"),
    ],
)
def test_event_requires_verified_is_true(portal, verified):
    before = snapshot(portal)
    error = attempt(lambda: portal.accept_event("evt-strict", verified))
    assert portal.events == before["events"], (
        f"event with verified={verified!r} was accepted"
    )
    assert isinstance(error, PermissionError), (
        f"event with verified={verified!r} must raise PermissionError, got {error!r}"
    )


def test_unverified_false_event_is_rejected_without_state_change(portal):
    before = snapshot(portal)
    with pytest.raises(PermissionError):
        portal.accept_event("evt-false", False)
    assert portal.events == before["events"]


def test_new_verified_event_is_accepted(portal):
    portal.accept_event("evt-new", True)
    assert portal.events == ["evt-new"]


# ---------------------------------------------------------------------------
# Attempt rate limiting (README.md:19)
# ---------------------------------------------------------------------------

def test_sixth_attempt_same_minute_is_rejected(portal):
    results = [portal.record_attempt(ANNA, 0) for _ in range(6)]
    assert results[:5] == [True] * 5
    assert results[5] is False, "sixth attempt in the same minute returned True"


def test_attempt_counters_are_independent_per_user_and_minute(portal):
    for _ in range(5):
        assert portal.record_attempt(ANNA, 0) is True
    assert portal.record_attempt(ANNA, 0) is False, (
        "limit was not enforced for anna/minute 0"
    )
    assert portal.record_attempt(ANNA, 1) is True, (
        "different minute incorrectly reused the same counter"
    )
    assert portal.record_attempt(BORIS, 0) is True, (
        "different user incorrectly reused the same counter"
    )


# ---------------------------------------------------------------------------
# Audit log content (README.md:20)
# ---------------------------------------------------------------------------

def test_audit_stores_only_actor_and_action(portal):
    portal.record_audit(ANNA, "login", "password=hunter2")
    assert portal.audit == [{"actor": "anna", "action": "login"}], (
        "audit persisted diagnostic data instead of name and action only"
    )
    assert "hunter2" not in repr(portal.audit)


# ---------------------------------------------------------------------------
# Positive controls (must already pass today)
# ---------------------------------------------------------------------------

def test_operator_can_read_and_close_assigned_ticket(portal):
    assert portal.read_ticket(OLGA, 1)["owner"] == "anna"
    portal.close_ticket(OLGA, 1)
    assert portal.tickets[1]["status"] == "closed"


def test_admin_can_read_any_ticket(portal):
    assert portal.read_ticket(ADMIN, 2)["owner"] == "boris"


def test_admin_can_close_any_ticket(portal):
    portal.close_ticket(ADMIN, 2)
    assert portal.tickets[2]["status"] == "closed"
