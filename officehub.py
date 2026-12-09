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

    @staticmethod
    def _can_read(actor, ticket):
        if actor.role == "admin":
            return True
        if actor.role == "employee":
            return ticket["owner"] == actor.name
        if actor.role == "operator":
            return ticket["operator"] == actor.name
        return False

    def list_tickets(self, actor):
        return [ticket.copy() for ticket in self.tickets.values() if self._can_read(actor, ticket)]

    def read_ticket(self, actor, ticket_id):
        ticket = self.tickets[ticket_id]
        if not self._can_read(actor, ticket):
            raise PermissionError("forbidden")
        return ticket.copy()

    def close_ticket(self, actor, ticket_id):
        if actor.role not in {"operator", "admin"}:
            raise PermissionError("forbidden")
        ticket = self.tickets[ticket_id]
        if not self._can_read(actor, ticket):
            raise PermissionError("forbidden")
        ticket["status"] = "closed"

    def create_ticket(self, actor, title):
        if not isinstance(title, str):
            raise ValueError("title must be text")
        title = title.strip()
        if not 1 <= len(title) <= 120:
            raise ValueError("title must contain 1 to 120 characters")
        ticket_id = max(self.tickets) + 1
        self.tickets[ticket_id] = {"owner": actor.name, "operator": None, "title": title, "status": "open"}
        return ticket_id

    def accept_event(self, event_id, verified):
        if verified is not True:
            raise PermissionError("unverified event")
        if event_id not in self.events:
            self.events.append(event_id)

    def record_attempt(self, actor, minute):
        key = (actor.name, minute)
        attempts = self.attempts.get(key, 0)
        if attempts >= 5:
            return False
        self.attempts[key] = attempts + 1
        return True

    def record_audit(self, actor, action, diagnostic):
        self.audit.append({"actor": actor.name, "action": action})


if __name__ == "__main__":
    portal = Portal()
    print("OfficeHub local demo:", portal.list_tickets(Actor("anna", "employee")))
