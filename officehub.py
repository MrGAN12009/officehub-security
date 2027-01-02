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

    def list_tickets(self, actor):
        if actor.role == "admin":
            return list(self.tickets.values())
        return [t for t in self.tickets.values() if t["owner"] == actor.name or t["operator"] == actor.name]

    def read_ticket(self, actor, ticket_id):
        return self.tickets[ticket_id].copy()

    def close_ticket(self, actor, ticket_id):
        if actor.role not in {"operator", "admin"}:
            raise PermissionError("forbidden")
        self.tickets[ticket_id]["status"] = "closed"

    def create_ticket(self, actor, title):
        if not isinstance(title, str):
            raise ValueError("ticket title must be a string")
        title = title.strip()
        if not 1 <= len(title) <= 120:
            raise ValueError("ticket title must contain 1 to 120 characters")
        ticket_id = max(self.tickets) + 1
        self.tickets[ticket_id] = {"owner": actor.name, "operator": None, "title": title, "status": "open"}
        return ticket_id

    def accept_event(self, event_id, verified):
        if not verified:
            raise PermissionError("unverified event")
        self.events.append(event_id)

    def record_attempt(self, actor, minute):
        key = (actor.name, minute)
        self.attempts[key] = self.attempts.get(key, 0) + 1
        return True

    def record_audit(self, actor, action, diagnostic):
        self.audit.append({"actor": actor.name, "action": action, "diagnostic": diagnostic})

if __name__ == "__main__":
    portal = Portal()
    print("OfficeHub local demo:", portal.list_tickets(Actor("anna", "employee")))
