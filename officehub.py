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

    def _can_read(self, actor, ticket):
        return (actor.role == "admin"
                or (actor.role == "employee" and ticket["owner"] == actor.name)
                or (actor.role == "operator" and ticket["operator"] == actor.name))

    def list_tickets(self, actor):
        return [t.copy() for t in self.tickets.values() if self._can_read(actor, t)]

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
        title = title.strip()
        if not 1 <= len(title) <= 120:
            raise ValueError("invalid title length")
        ticket_id = max(self.tickets) + 1
        self.tickets[ticket_id] = {"owner": actor.name, "operator": None, "title": title, "status": "open"}
        return ticket_id

    def accept_event(self, event_id, verified):
        if not verified:
            raise PermissionError("unverified event")
        if event_id not in self.events:
            self.events.append(event_id)

    def record_attempt(self, actor, minute):
        key = (actor.name, minute)
        if self.attempts.get(key, 0) >= 5:
            return False
        self.attempts[key] = self.attempts.get(key, 0) + 1
        return True

    def record_audit(self, actor, action, diagnostic):
        self.audit.append({"actor": actor.name, "action": action})

if __name__ == "__main__":
    portal = Portal()
    print("OfficeHub local demo:", portal.list_tickets(Actor("anna", "employee")))
