from copy import deepcopy

import pytest

from officehub import Actor, Portal


@pytest.fixture
def portal():
    return Portal()


def assert_denied_unchanged(portal, error, operation):
    before = deepcopy(vars(portal))
    try:
        with pytest.raises(error):
            operation()
    finally:
        assert vars(portal) == before, "Rejected operation changed Portal state"


@pytest.mark.parametrize('actor', [Actor('anna', 'employee'), Actor('olga', 'operator')], ids=['employee', 'operator'])
def test_sec01_read_forbidden(portal, actor):
    assert_denied_unchanged(portal, PermissionError, lambda: portal.read_ticket(actor, 2))


def test_sec02_close_unassigned(portal):
    assert_denied_unchanged(portal, PermissionError, lambda: portal.close_ticket(Actor('olga', 'operator'), 2))


@pytest.mark.parametrize('role', ['employee', 'operator'])
def test_sec03_list_role_filter(portal, role):
    # Synthetic overlap: one actor owns ticket 1 and is assigned ticket 2.
    portal.tickets[2]['operator'] = 'anna'
    before = deepcopy(vars(portal))
    expected = [before['tickets'][1 if role == 'employee' else 2]]
    result = portal.list_tickets(Actor('anna', role))
    assert vars(portal) == before
    assert result == expected


def test_sec04_list_is_detached(portal):
    before = deepcopy(vars(portal))
    result = portal.list_tickets(Actor('anna', 'employee'))
    result[0]['status'] = 'closed'
    assert vars(portal) == before


@pytest.mark.parametrize('title', ['', '   ', 'x' * 121], ids=['empty', 'blank', 'too_long'])
def test_sec05_invalid_title(portal, title):
    assert_denied_unchanged(portal, ValueError, lambda: portal.create_ticket(Actor('anna', 'employee'), title))


def test_sec05_trim_title(portal):
    before = deepcopy(vars(portal))
    ticket_id = portal.create_ticket(Actor('anna', 'employee'), '  Laptop  ')
    before['tickets'][ticket_id] = dict(owner='anna', operator=None, title='Laptop', status='open')
    assert vars(portal) == before


def test_sec06_duplicate_event(portal):
    portal.accept_event('evt-1', True)
    before = deepcopy(vars(portal))
    portal.accept_event('evt-1', True)
    assert vars(portal) == before


def test_sec07_attempt_limit(portal):
    actor = Actor('anna', 'employee')
    assert all(portal.record_attempt(actor, 10) is True for _ in range(5))
    before = deepcopy(vars(portal))
    result = portal.record_attempt(actor, 10)
    # Contract does not specify whether rejected attempts are counted.
    assert {k: v for k, v in vars(portal).items() if k != 'attempts'} == {k: v for k, v in before.items() if k != 'attempts'}
    assert {k: v for k, v in portal.attempts.items() if k != ('anna', 10)} == {k: v for k, v in before['attempts'].items() if k != ('anna', 10)}
    assert result is False


def test_sec08_audit_minimal_fields(portal):
    before = deepcopy(vars(portal))
    portal.record_audit(Actor('anna', 'employee'), 'read', 'synthetic diagnostic')
    before['audit'].append({'actor': 'anna', 'action': 'read'})
    assert vars(portal) == before
