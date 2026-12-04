from officehub import Actor, Portal

def test_employee_list():
    assert len(Portal().list_tickets(Actor("anna", "employee"))) == 1

def test_admin_list():
    assert len(Portal().list_tickets(Actor("admin", "admin"))) == 2

def test_valid_event():
    p = Portal(); p.accept_event("evt-1", True)
    assert p.events == ["evt-1"]
