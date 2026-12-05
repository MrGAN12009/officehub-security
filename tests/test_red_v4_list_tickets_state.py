"""RED test for V4: list_tickets exposes mutable internal state.

Contract: reading tickets must not let an employee change them. In particular,
an employee must not be able to close a ticket except through close_ticket(),
which is forbidden for employees.
"""
from copy import deepcopy

from officehub import Actor, Portal

ANNA = Actor("anna", "employee")


def test_employee_cannot_close_ticket_through_list_tickets_result():
    portal = Portal()
    state_before = deepcopy(portal.tickets)

    visible = portal.list_tickets(ANNA)
    assert [t["owner"] for t in visible] == ["anna"]

    # list_tickets is a read operation. Its result must not alias the
    # dictionaries stored inside Portal.tickets.
    visible[0]["status"] = "closed"

    assert portal.tickets == state_before, (
        "list_tickets returned a writable reference to Portal.tickets: "
        "mutating the read result changed Portal state and allowed an "
        "employee to close a ticket without close_ticket()."
    )
