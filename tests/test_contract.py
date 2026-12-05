import pytest

from officehub import Actor, Portal

ANNA = Actor("anna", "employee")
BORIS = Actor("boris", "employee")
OLGA_EMP = Actor("olga", "employee")
IVAN = Actor("ivan", "operator")
OLGA = Actor("olga", "operator")
ADMIN = Actor("admin", "admin")


def test_employee_reads_only_own_tickets():
    portal = Portal()
    assert [t["owner"] for t in portal.list_tickets(ANNA)] == ["anna"]
    # An employee whose name happens to match an operator assignment still
    # must not see that operator's queue.
    assert portal.list_tickets(OLGA_EMP) == []


def test_operator_reads_only_assigned_tickets():
    portal = Portal()
    assert [t["owner"] for t in portal.list_tickets(IVAN)] == ["boris"]


def test_employee_cannot_read_foreign_ticket():
    portal = Portal()
    before = portal.tickets[2].copy()

    with pytest.raises(PermissionError):
        portal.read_ticket(ANNA, 2)

    assert portal.tickets[2] == before


def test_operator_cannot_read_unassigned_ticket():
    portal = Portal()
    before = portal.tickets[1].copy()

    with pytest.raises(PermissionError):
        portal.read_ticket(IVAN, 1)

    assert portal.tickets[1] == before


def test_authorized_reads_succeed():
    portal = Portal()
    assert portal.read_ticket(ANNA, 1)["owner"] == "anna"
    assert portal.read_ticket(IVAN, 2)["operator"] == "ivan"
    assert portal.read_ticket(ADMIN, 1)["owner"] == "anna"
    assert portal.read_ticket(ADMIN, 2)["owner"] == "boris"


def test_employee_cannot_close_ticket():
    portal = Portal()

    with pytest.raises(PermissionError):
        portal.close_ticket(ANNA, 1)

    assert portal.tickets[1]["status"] == "open"


def test_operator_cannot_close_unassigned_ticket():
    portal = Portal()
    before = portal.tickets[1].copy()

    with pytest.raises(PermissionError):
        portal.close_ticket(IVAN, 1)

    assert portal.tickets[1] == before


def test_operator_closes_assigned_ticket():
    portal = Portal()
    portal.close_ticket(OLGA, 1)
    assert portal.tickets[1]["status"] == "closed"


def test_admin_closes_any_ticket():
    portal = Portal()
    portal.close_ticket(ADMIN, 2)
    assert portal.tickets[2]["status"] == "closed"


@pytest.mark.parametrize("bad_title", ["", "   ", "\t\n", "x" * 121])
def test_create_ticket_rejects_invalid_title_without_state_change(bad_title):
    portal = Portal()
    before = {key: value.copy() for key, value in portal.tickets.items()}

    with pytest.raises(ValueError):
        portal.create_ticket(ANNA, bad_title)

    assert portal.tickets == before


def test_create_ticket_trims_title_and_accepts_boundaries():
    portal = Portal()
    ticket_id = portal.create_ticket(ANNA, "   One character title   ")
    assert portal.tickets[ticket_id]["title"] == "One character title"

    assert portal.create_ticket(ANNA, "a") == 4
    assert portal.create_ticket(ANNA, "b" * 120) == 5


def test_unverified_event_is_rejected_without_state_change():
    portal = Portal()
    before = portal.events.copy()

    with pytest.raises(PermissionError):
        portal.accept_event("evt-1", verified=False)

    assert portal.events == before


def test_duplicate_event_is_idempotent():
    portal = Portal()
    portal.accept_event("evt-1", verified=True)
    portal.accept_event("evt-1", verified=True)
    assert portal.events == ["evt-1"]


def test_attempt_limit_is_five_per_user_and_minute():
    portal = Portal()
    assert [portal.record_attempt(ANNA, 10) for _ in range(5)] == [True] * 5
    assert portal.record_attempt(ANNA, 10) is False

    # Different minute and different user have independent counters.
    assert portal.record_attempt(ANNA, 11) is True
    assert portal.record_attempt(BORIS, 10) is True


def test_audit_stores_only_actor_and_action():
    portal = Portal()
    portal.record_audit(ANNA, "close_ticket", "password=hunter2")
    assert portal.audit == [{"actor": "anna", "action": "close_ticket"}]
