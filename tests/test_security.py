"""Negative tests for the OfficeHub contract (README). Each test maps to one clause."""
import pytest

from officehub import Actor, Portal

ANNA = Actor("anna", "employee")      # owner of ticket 1
BORIS = Actor("boris", "employee")    # owner of ticket 2
OLGA = Actor("olga", "operator")      # operator of ticket 1
IVAN = Actor("ivan", "operator")      # operator of ticket 2
ADMIN = Actor("root", "admin")


# --- read access -----------------------------------------------------------
def test_employee_reads_own_ticket():
    assert Portal().read_ticket(ANNA, 1)["title"] == "Laptop"


def test_employee_cannot_read_foreign_ticket():
    with pytest.raises(PermissionError):
        Portal().read_ticket(ANNA, 2)


def test_operator_reads_assigned_ticket():
    assert Portal().read_ticket(OLGA, 1)["title"] == "Laptop"


def test_operator_cannot_read_unassigned_ticket():
    with pytest.raises(PermissionError):
        Portal().read_ticket(OLGA, 2)


def test_admin_reads_any_ticket():
    p = Portal()
    assert p.read_ticket(ADMIN, 1)["title"] == "Laptop"
    assert p.read_ticket(ADMIN, 2)["title"] == "Monitor"


def test_unknown_role_cannot_read():
    with pytest.raises(PermissionError):
        Portal().read_ticket(Actor("anna", "guest"), 1)


# --- list access -----------------------------------------------------------
def test_employee_with_operator_name_sees_only_own_tickets():
    # "olga" is the operator of ticket 1 but acts here as an employee: no own tickets
    assert Portal().list_tickets(Actor("olga", "employee")) == []


def test_operator_list_contains_only_assigned_tickets():
    # "anna" owns ticket 1 but as an operator she is not assigned to it
    assert Portal().list_tickets(Actor("anna", "operator")) == []


def test_unknown_role_cannot_list():
    with pytest.raises(PermissionError):
        Portal().list_tickets(Actor("anna", "guest"))


# --- close access ----------------------------------------------------------
def test_operator_closes_assigned_ticket():
    p = Portal()
    p.close_ticket(OLGA, 1)
    assert p.tickets[1]["status"] == "closed"


def test_operator_cannot_close_unassigned_ticket_and_state_is_unchanged():
    p = Portal()
    with pytest.raises(PermissionError):
        p.close_ticket(OLGA, 2)
    assert p.tickets[2]["status"] == "open"


def test_employee_cannot_close_ticket_and_state_is_unchanged():
    p = Portal()
    with pytest.raises(PermissionError):
        p.close_ticket(ANNA, 1)
    assert p.tickets[1]["status"] == "open"


def test_admin_closes_any_ticket():
    p = Portal()
    p.close_ticket(ADMIN, 2)
    assert p.tickets[2]["status"] == "closed"


# --- ticket title validation -----------------------------------------------
@pytest.mark.parametrize("title", ["", "   ", "\n\t ", "x" * 121, "  " + "x" * 121 + "  "])
def test_invalid_title_raises_and_state_is_unchanged(title):
    p = Portal()
    with pytest.raises(ValueError):
        p.create_ticket(ANNA, title)
    assert set(p.tickets) == {1, 2}


def test_title_is_stored_stripped():
    p = Portal()
    tid = p.create_ticket(ANNA, "  Mouse  ")
    assert p.tickets[tid]["title"] == "Mouse"


@pytest.mark.parametrize("title", ["x", "x" * 120, "  " + "x" * 120 + "  "])
def test_boundary_titles_are_accepted(title):
    p = Portal()
    tid = p.create_ticket(ANNA, title)
    assert p.tickets[tid]["title"] == title.strip()


# --- integration events ----------------------------------------------------
def test_unverified_event_is_rejected_and_not_stored():
    p = Portal()
    with pytest.raises(PermissionError):
        p.accept_event("evt-1", False)
    assert p.events == []


@pytest.mark.parametrize("verified", [1, "yes", "False", [1]])
def test_only_verified_true_is_accepted(verified):
    p = Portal()
    with pytest.raises(PermissionError):
        p.accept_event("evt-1", verified)
    assert p.events == []


def test_repeated_event_id_is_stored_once():
    p = Portal()
    p.accept_event("evt-1", True)
    p.accept_event("evt-1", True)
    assert p.events == ["evt-1"]


# --- attempt limit ---------------------------------------------------------
def test_sixth_attempt_in_one_minute_is_rejected():
    p = Portal()
    assert [p.record_attempt(ANNA, 10) for _ in range(5)] == [True] * 5
    assert p.record_attempt(ANNA, 10) is False
    assert p.record_attempt(ANNA, 10) is False


def test_attempt_counters_are_independent_per_minute_and_user():
    p = Portal()
    for _ in range(5):
        p.record_attempt(ANNA, 10)
    assert p.record_attempt(ANNA, 11) is True
    assert p.record_attempt(BORIS, 10) is True


# --- audit log -------------------------------------------------------------
def test_audit_stores_only_name_and_action():
    p = Portal()
    p.record_audit(ANNA, "login", "password=hunter2")
    assert p.audit == [{"actor": "anna", "action": "login"}]
    assert "hunter2" not in str(p.audit)


# --- read results must not expose internal state ---------------------------
@pytest.mark.parametrize("actor", [ANNA, ADMIN], ids=["employee", "admin"])
def test_list_result_cannot_mutate_internal_tickets(actor):
    p = Portal()
    for ticket in p.list_tickets(actor):
        ticket["status"] = "closed"
        ticket["title"] = "hacked"
    assert p.tickets[1] == {"owner": "anna", "operator": "olga", "title": "Laptop", "status": "open"}
    assert p.tickets[2] == {"owner": "boris", "operator": "ivan", "title": "Monitor", "status": "open"}


def test_read_result_is_a_copy():
    p = Portal()
    p.read_ticket(ANNA, 1)["status"] = "closed"
    assert p.tickets[1]["status"] == "open"


# --- denied operations are atomic: the whole portal state stays the same ----
def test_denied_operations_leave_whole_state_unchanged():
    import copy

    p = Portal()
    before = copy.deepcopy(vars(p))
    calls = [
        lambda: p.read_ticket(ANNA, 2),
        lambda: p.close_ticket(OLGA, 2),
        lambda: p.close_ticket(ANNA, 1),
        lambda: p.create_ticket(ANNA, "   "),
        lambda: p.accept_event("evt-1", False),
    ]
    for call in calls:
        with pytest.raises((PermissionError, ValueError)):
            call()
    assert vars(p) == before
