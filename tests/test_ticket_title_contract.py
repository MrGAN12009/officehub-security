from copy import deepcopy

from officehub import Actor, Portal


def test_blank_ticket_title_is_rejected_without_changing_state():
    portal = Portal()
    actor = Actor("anna", "employee")
    state_before = deepcopy(vars(portal))

    raised_value_error = False
    try:
        portal.create_ticket(actor, " \t ")
    except ValueError:
        raised_value_error = True

    assert {
        "raised_value_error": raised_value_error,
        "state_unchanged": vars(portal) == state_before,
    } == {
        "raised_value_error": True,
        "state_unchanged": True,
    }
