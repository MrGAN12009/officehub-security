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

    def _can_access(self, actor, ticket):
        if actor.role == "admin":
            return True
        if actor.role == "operator":
            return ticket["operator"] == actor.name
        if actor.role == "employee":
            return ticket["owner"] == actor.name
        return False

    def list_tickets(self, actor):
        return [t.copy() for t in self.tickets.values() if self._can_access(actor, t)]

    def read_ticket(self, actor, ticket_id):
        ticket = self.tickets[ticket_id]
        if not self._can_access(actor, ticket):
            raise PermissionError("forbidden")
        return ticket.copy()

    def close_ticket(self, actor, ticket_id):
        if actor.role not in {"operator", "admin"}:
            raise PermissionError("forbidden")
        ticket = self.tickets[ticket_id]
        if not self._can_access(actor, ticket):
            raise PermissionError("forbidden")
        ticket["status"] = "closed"

    def create_ticket(self, actor, title):
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 120:
            raise ValueError("title must contain 1-120 characters after strip")
        title = title.strip()
        ticket_id = max(self.tickets) + 1
        self.tickets[ticket_id] = {"owner": actor.name, "operator": None, "title": title, "status": "open"}
        return ticket_id

    def accept_event(self, event_id, verified):
        if not verified:
            raise PermissionError("unverified event")
        if event_id in self.events:
            return
        self.events.append(event_id)

    def record_attempt(self, actor, minute):
        key = (actor.name, minute)
        attempts = self.attempts.get(key, 0)
        if attempts >= 5:
            return False
        self.attempts[key] = attempts + 1
        return True

    def record_audit(self, actor, action, diagnostic):
        # Diagnostic data is accepted for caller compatibility but never stored.
        self.audit.append({"actor": actor.name, "action": action})

if __name__ == "__main__":
    portal = Portal()
    print("OfficeHub local demo:", portal.list_tickets(Actor("anna", "employee")))
