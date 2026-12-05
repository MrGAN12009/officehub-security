"""Local-only educational policy simulator. No networking or real accounts."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Actor:
    name: str
    role: str

class Portal:
    def __init__(self):
        self.tickets = {1: {"owner": "anna", "operator": "olga", "title": "Laptop", "status": "open"},
                        2: {"owner": "boris", "operator": "ivan", "title": "Monitor", "status": "open"}}
        self.events = []
        self.audit = []
        self.attempts = {}

    def _authorize_ticket(self, actor, ticket_id):
        ticket = self.tickets.get(ticket_id)
        if ticket is None:
            raise PermissionError("forbidden")
        if actor.role == "admin":
            return ticket
        if actor.role == "employee" and ticket["owner"] == actor.name:
            return ticket
        if actor.role == "operator" and ticket["operator"] == actor.name:
            return ticket
        raise PermissionError("forbidden")

    def list_tickets(self, actor):
        if actor.role == "admin":
            visible = self.tickets.values()
        elif actor.role == "employee":
            visible = (t for t in self.tickets.values() if t["owner"] == actor.name)
        elif actor.role == "operator":
            visible = (t for t in self.tickets.values() if t["operator"] == actor.name)
        else:
            visible = ()
        return [t.copy() for t in visible]

    def read_ticket(self, actor, ticket_id):
        return self._authorize_ticket(actor, ticket_id).copy()

    def close_ticket(self, actor, ticket_id):
        if actor.role == "employee":
            raise PermissionError("forbidden")
        self._authorize_ticket(actor, ticket_id)["status"] = "closed"

    def create_ticket(self, actor, title):
        title = title.strip()
        if not 1 <= len(title) <= 120:
            raise ValueError("title must contain 1-120 characters after strip")
        ticket_id = max(self.tickets) + 1
        self.tickets[ticket_id] = {"owner": actor.name, "operator": None, "title": title, "status": "open"}
        return ticket_id

    def accept_event(self, event_id, verified):
        if verified is not True:
            raise PermissionError("unverified event")
        if event_id in self.events:
            return
        self.events.append(event_id)

    def record_attempt(self, actor, minute):
        key = (actor.name, minute)
        count = self.attempts.get(key, 0)
        if count >= 5:
            return False
        self.attempts[key] = count + 1
        return True

    def record_audit(self, actor, action, diagnostic):
        self.audit.append({"actor": actor.name, "action": action})

if __name__ == "__main__":
    portal = Portal()
    print("OfficeHub local demo:", portal.list_tickets(Actor("anna", "employee")))
