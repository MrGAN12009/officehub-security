import pytest

from officehub import Actor, Portal


@pytest.mark.parametrize("title", ["x", "x" * 120], ids=["one-character", "120-characters"])
def test_title_boundaries_and_trim(title):
    portal = Portal()
    actor = Actor("anna", "employee")
    ticket_id = portal.create_ticket(actor, f" {title} ")
    assert portal.read_ticket(actor, ticket_id)["title"] == title
