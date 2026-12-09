"""Contract coverage for the protected local simulator and its input boundary."""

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
        assert vars(portal) == before


# Relationship is relative to actor "alex" and ticket 1. Ticket 2 is unrelated.
ROLE_RELATIONSHIPS = [
    ("employee", "alex", "other", (1,), True, False),
    ("employee", "other", "alex", (), False, False),
    ("employee", "alex", "alex", (1,), True, False),
    ("employee", "other", "other", (), False, False),
    ("operator", "alex", "other", (), False, False),
    ("operator", "other", "alex", (1,), True, True),
    ("operator", "alex", "alex", (1,), True, True),
    ("operator", "other", "other", (), False, False),
    ("admin", "alex", "other", (1, 2), True, True),
    ("admin", "other", "alex", (1, 2), True, True),
    ("admin", "alex", "alex", (1, 2), True, True),
    ("admin", "other", "other", (1, 2), True, True),
]
RELATIONSHIP_IDS = [
    f"{role}-{relation}"
    for role in ("employee", "operator", "admin")
    for relation in ("owner-only", "assigned-only", "both", "neither")
]


@pytest.fixture(params=ROLE_RELATIONSHIPS, ids=RELATIONSHIP_IDS)
def role_case(request, portal):
    role, owner, operator, visible_ids, can_read, can_close = request.param
    portal.tickets[1].update(owner=owner, operator=operator)
    return Actor("alex", role), visible_ids, can_read, can_close


def test_list_role_relationship_matrix_returns_detached_results(portal, role_case):
    actor, visible_ids, _, _ = role_case
    before = deepcopy(vars(portal))
    expected = [deepcopy(portal.tickets[ticket_id]) for ticket_id in visible_ids]

    result = portal.list_tickets(actor)

    assert result == expected
    assert vars(portal) == before
    for ticket in result:
        ticket.update(owner="changed", operator="changed", title="changed", status="closed")
    result.clear()
    assert vars(portal) == before


def test_read_role_relationship_matrix_returns_detached_result(portal, role_case):
    actor, _, can_read, _ = role_case
    if not can_read:
        assert_rejected_without_mutation(
            portal, PermissionError, lambda: portal.read_ticket(actor, 1)
        )
        return

    before = deepcopy(vars(portal))
    result = portal.read_ticket(actor, 1)

    assert result == before["tickets"][1]
    assert vars(portal) == before
    result.update(owner="changed", operator="changed", title="changed", status="closed")
    result.clear()
    assert vars(portal) == before


def test_close_role_relationship_matrix_changes_only_authorized_status(portal, role_case):
    actor, _, _, can_close = role_case
    if not can_close:
        assert_rejected_without_mutation(
            portal, PermissionError, lambda: portal.close_ticket(actor, 1)
        )
        return

    expected = deepcopy(vars(portal))
    expected["tickets"][1]["status"] = "closed"

    portal.close_ticket(actor, 1)

    assert vars(portal) == expected


def test_operator_cannot_read_or_close_ticket_without_assignment(portal):
    actor = Actor("anna", "operator")
    portal.tickets[1]["operator"] = None
    before = deepcopy(vars(portal))
    assert portal.list_tickets(actor) == []
    assert vars(portal) == before
    assert_rejected_without_mutation(
        portal, PermissionError, lambda: portal.read_ticket(actor, 1)
    )
    assert_rejected_without_mutation(
        portal, PermissionError, lambda: portal.close_ticket(actor, 1)
    )


@pytest.mark.parametrize("role", ["employee", "operator", "admin"])
@pytest.mark.parametrize("length", [1, 120])
def test_title_normalized_boundaries_create_exactly_one_ticket(portal, role, length):
    actor = Actor("creator", role)
    title = "я" * length
    expected = deepcopy(vars(portal))
    expected["tickets"][3] = {
        "owner": "creator", "operator": None, "title": title, "status": "open"
    }

    ticket_id = portal.create_ticket(actor, f" \t\n{title}\n\t ")

    assert ticket_id == 3
    assert vars(portal) == expected


@pytest.mark.parametrize(
    "title", ["\t\n", " \t" + "я" * 121 + "\n "], ids=["normalized-empty", "normalized-121"]
)
def test_normalized_title_outside_boundaries_creates_no_ticket(portal, title):
    assert_rejected_without_mutation(
        portal, ValueError, lambda: portal.create_ticket(Actor("anna", "employee"), title)
    )


@pytest.mark.parametrize("title", [b"Laptop", None, 123, ["Laptop"]])
def test_non_text_title_creates_no_ticket(portal, title):
    assert_rejected_without_mutation(
        portal, ValueError, lambda: portal.create_ticket(Actor("anna", "employee"), title)
    )


@pytest.mark.parametrize(
    "verified", [False, None, 0, 1, 1.0, "true", [True], {"verified": True}],
    ids=["false", "none", "zero", "integer-one", "float-one", "text", "list", "mapping"],
)
@pytest.mark.parametrize("event_id", ["new-event", "existing-event"])
def test_only_literal_true_accepts_event_without_mutation_on_rejection(portal, event_id, verified):
    portal.accept_event("existing-event", True)
    assert_rejected_without_mutation(
        portal, PermissionError, lambda: portal.accept_event(event_id, verified)
    )


def test_verified_event_effect_deduplication_and_instance_scope(portal):
    other_portal = Portal()
    other_before = deepcopy(vars(other_portal))
    expected = deepcopy(vars(portal))
    expected["events"] = ["evt-1"]

    portal.accept_event("evt-1", True)

    assert vars(portal) == expected
    assert vars(other_portal) == other_before
    portal.accept_event("evt-1", True)
    assert vars(portal) == expected

    other_portal.accept_event("evt-1", True)
    other_before["events"] = ["evt-1"]
    assert vars(other_portal) == other_before
    assert vars(portal) == expected

    portal.accept_event("evt-2", True)
    expected["events"].append("evt-2")
    assert vars(portal) == expected


def test_attempt_limit_rejects_all_later_attempts_and_separates_keys(portal):
    actor = Actor("anna", "employee")
    expected = deepcopy(vars(portal))

    for attempt in range(1, 6):
        assert portal.record_attempt(actor, 100) is True
        expected["attempts"][("anna", 100)] = attempt
        assert vars(portal) == expected

    for _ in range(3):
        before = deepcopy(vars(portal))
        assert portal.record_attempt(actor, 100) is False
        after = deepcopy(vars(portal))
        # A rejected attempt may still increment its own bucket under README.
        after["attempts"].pop(("anna", 100))
        before["attempts"].pop(("anna", 100))
        assert after == before

    # Role changes do not create a new user's allowance.
    assert portal.record_attempt(Actor("anna", "admin"), 100) is False
    for independent_actor, minute in [(Actor("boris", "employee"), 100), (actor, 101)]:
        for _ in range(5):
            assert portal.record_attempt(independent_actor, minute) is True
        assert portal.record_attempt(independent_actor, minute) is False
    assert portal.record_attempt(actor, 100) is False


def test_audit_exact_record_and_diagnostic_mutation_do_not_affect_state(portal):
    diagnostic = {"debug": ["synthetic-only"]}
    expected = deepcopy(vars(portal))
    expected["audit"] = [{"actor": "anna", "action": "read_ticket"}]

    portal.record_audit(Actor("anna", "employee"), "read_ticket", diagnostic)

    assert vars(portal) == expected
    diagnostic["debug"].append("changed")
    assert vars(portal) == expected
    portal.record_audit(Actor("olga", "operator"), "close_ticket", None)
    expected["audit"].append({"actor": "olga", "action": "close_ticket"})
    assert vars(portal) == expected


@pytest.mark.parametrize("role", ["employee", "operator", "admin", "unsupported"])
def test_missing_ticket_read_raises_key_error_without_mutation(portal, role):
    assert_rejected_without_mutation(
        portal, KeyError, lambda: portal.read_ticket(Actor("anna", role), 999)
    )


@pytest.mark.parametrize("role", ["operator", "admin"])
def test_missing_ticket_close_raises_key_error_for_eligible_role(portal, role):
    assert_rejected_without_mutation(
        portal, KeyError, lambda: portal.close_ticket(Actor("anna", role), 999)
    )


@pytest.mark.parametrize("role", ["employee", "unsupported"])
def test_missing_ticket_close_rejects_ineligible_role_without_mutation(portal, role):
    assert_rejected_without_mutation(
        portal, PermissionError, lambda: portal.close_ticket(Actor("anna", role), 999)
    )


def test_unsupported_role_has_no_ticket_visibility_or_close_permission(portal):
    actor = Actor("anna", "unsupported")
    before = deepcopy(vars(portal))
    assert portal.list_tickets(actor) == []
    assert vars(portal) == before
    assert_rejected_without_mutation(
        portal, PermissionError, lambda: portal.read_ticket(actor, 1)
    )
    assert_rejected_without_mutation(
        portal, PermissionError, lambda: portal.close_ticket(actor, 1)
    )
