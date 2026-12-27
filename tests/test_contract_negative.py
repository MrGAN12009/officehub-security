"""Isolated contract regressions: every case starts with a fresh Portal."""

from copy import deepcopy

import pytest

from officehub import Actor, Portal


@pytest.fixture
def portal():
    return Portal()


def assert_rejected_without_mutation(portal, exception, operation):
    before = deepcopy(vars(portal))
    try:
        with pytest.raises(exception):
            operation()
    finally:
        assert vars(portal) == before, "Rejected operation changed portal state"


@pytest.mark.parametrize(
    "actor",
    [Actor("anna", "employee"), Actor("olga", "operator")],
    ids=["employee-other-owner", "operator-not-assigned"],
)
def test_read_foreign_ticket_is_rejected_without_mutation(portal, actor):
    assert_rejected_without_mutation(
        portal, PermissionError, lambda: portal.read_ticket(actor, 2)
    )


@pytest.mark.parametrize(
    "actor",
    [Actor("olga", "employee"), Actor("anna", "operator")],
    ids=["employee-matches-operator", "operator-matches-owner"],
)
def test_list_uses_role_specific_relationship_without_mutation(portal, actor):
    before = deepcopy(vars(portal))
    result = portal.list_tickets(actor)
    assert vars(portal) == before
    assert result == [], "Role must not inherit the other role's ticket access"


@pytest.mark.parametrize(
    "actor",
    [Actor("anna", "employee"), Actor("root", "admin")],
    ids=["employee", "admin"],
)
def test_list_result_cannot_mutate_internal_tickets(portal, actor):
    before = deepcopy(vars(portal))
    result = portal.list_tickets(actor)
    assert vars(portal) == before
    assert result
    result[0]["status"] = "closed"
    assert vars(portal) == before, "Read result exposes mutable internal tickets"


def test_operator_cannot_close_unassigned_ticket_without_mutation(portal):
    assert_rejected_without_mutation(
        portal,
        PermissionError,
        lambda: portal.close_ticket(Actor("olga", "operator"), 2),
    )


@pytest.mark.parametrize("title", ["", "   ", "x" * 121], ids=["empty", "spaces", "too-long"])
def test_invalid_title_is_rejected_without_mutation(portal, title):
    assert_rejected_without_mutation(
        portal,
        ValueError,
        lambda: portal.create_ticket(Actor("anna", "employee"), title),
    )


def test_create_stores_trimmed_title_and_only_adds_expected_ticket(portal):
    expected = deepcopy(vars(portal))
    ticket_id = max(portal.tickets) + 1
    expected["tickets"][ticket_id] = {
        "owner": "anna", "operator": None, "title": "Laptop", "status": "open"
    }
    result = portal.create_ticket(Actor("anna", "employee"), "  Laptop  ")
    assert result == ticket_id
    assert vars(portal) == expected


def test_duplicate_event_does_not_change_state(portal):
    portal.accept_event("evt-1", True)
    before = deepcopy(vars(portal))
    portal.accept_event("evt-1", True)
    assert vars(portal) == before, "Duplicate event changed portal state"


def test_sixth_attempt_is_denied_and_other_state_is_unchanged(portal):
    actor = Actor("anna", "employee")
    portal.record_attempt(Actor("boris", "employee"), 100)
    portal.record_attempt(actor, 99)
    for _ in range(5):
        assert portal.record_attempt(actor, 100) is True
    before = deepcopy(vars(portal))
    result = portal.record_attempt(actor, 100)
    after = deepcopy(vars(portal))
    # The contract allows counting rejected attempts; only this bucket may change.
    after["attempts"].pop(("anna", 100))
    before["attempts"].pop(("anna", 100))
    assert after == before
    assert result is False, "Sixth attempt in the same minute must be denied"


def test_audit_stores_only_actor_and_action(portal):
    expected = deepcopy(vars(portal))
    expected["audit"].append({"actor": "anna", "action": "read_ticket"})
    portal.record_audit(
        Actor("anna", "employee"), "read_ticket", {"debug": "synthetic-only"}
    )
    assert vars(portal) == expected, "Audit must not store diagnostic data"
