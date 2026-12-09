import pytest

from officehub import Actor, Portal


@pytest.fixture
def portal():
    return Portal()


@pytest.mark.parametrize(
    "role,is_owner,is_assigned,allowed",
    [
        ("employee", True, False, True),
        ("employee", False, True, False),
        ("operator", False, True, True),
        ("operator", True, False, False),
        ("admin", False, False, True),
        ("unknown", True, True, False),
    ],
)
def test_read_policy(role, is_owner, is_assigned, allowed):
    actor = Actor("person", role)
    ticket = {
        "owner": actor.name if is_owner else "owner",
        "operator": actor.name if is_assigned else "operator",
    }
    assert Portal._can_read(actor, ticket) is allowed


@pytest.mark.parametrize(
    "name,role,ticket_id,title",
    [
        ("anna", "employee", 1, "Laptop"),
        ("ivan", "operator", 2, "Monitor"),
        ("admin", "admin", 1, "Laptop"),
        ("admin", "admin", 2, "Monitor"),
    ],
)
def test_authorized_read(portal, name, role, ticket_id, title):
    assert portal.read_ticket(Actor(name, role), ticket_id)["title"] == title


@pytest.mark.parametrize("name,role", [("olga", "operator"), ("admin", "admin")])
def test_authorized_close(portal, name, role):
    actor = Actor(name, role)
    portal.close_ticket(actor, 1)
    assert portal.read_ticket(actor, 1)["status"] == "closed"


def test_employee_cannot_close_own_ticket(portal):
    actor = Actor("anna", "employee")
    with pytest.raises(PermissionError):
        portal.close_ticket(actor, 1)
    assert portal.read_ticket(actor, 1)["status"] == "open"


@pytest.mark.parametrize("title", ["", " \t ", "x" * 121, None])
def test_invalid_title_is_validation_error(portal, title):
    original = portal.list_tickets(Actor("admin", "admin"))
    with pytest.raises(ValueError):
        portal.create_ticket(Actor("anna", "employee"), title)
    assert portal.list_tickets(Actor("admin", "admin")) == original


def test_first_five_attempts_and_independent_buckets(portal):
    anna = Actor("anna", "employee")
    boris = Actor("boris", "employee")
    assert all(portal.record_attempt(anna, 100) for _ in range(5))
    assert portal.record_attempt(anna, 101) is True
    assert portal.record_attempt(boris, 100) is True


def test_distinct_verified_events_keep_their_order(portal):
    portal.accept_event("event-one", True)
    portal.accept_event("event-two", True)
    assert portal.events == ["event-one", "event-two"]


def test_explicitly_unverified_event_is_rejected(portal):
    with pytest.raises(PermissionError):
        portal.accept_event("event-one", False)
    assert portal.events == []


def test_audit_record_has_only_contract_fields(portal):
    portal.record_audit(Actor("olga", "operator"), "closed", None)
    assert portal.audit == [{"actor": "olga", "action": "closed"}]
