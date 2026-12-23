"""Build an offline snapshot from independent, synthetic Portal sessions."""
import json
from pathlib import Path

from officehub import Actor, Portal


def inspect_ticket(actor, number):
    read_session = Portal()
    try:
        title = read_session.read_ticket(actor, number)["title"]
    except PermissionError:
        title = None

    close_session = Portal()
    try:
        close_session.close_ticket(actor, number)
        outcome = "Выполнено"
    except PermissionError:
        outcome = "Отказ"
    ticket = Portal().tickets[number]
    return dict(number=number, title=title, outcome=outcome,
                owner=ticket["owner"], operator=ticket["operator"],
                state=close_session.tickets[number]["status"])


def snapshot():
    people = [("anna", "employee", "Анна", "Сотрудник"),
              ("boris", "employee", "Борис", "Сотрудник"),
              ("olga", "operator", "Ольга", "Оператор"),
              ("ivan", "operator", "Иван", "Оператор"),
              ("admin", "admin", "Администратор", "Администратор")]
    rows = []
    for login, role, name, label in people:
        actor = Actor(login, role)
        rows.append(dict(name=name, role=label, login=login,
                         visible=[t["title"] for t in Portal().list_tickets(actor)],
                         tickets=[inspect_ticket(actor, n) for n in Portal().tickets]))
    return rows


if __name__ == "__main__":
    template = Path(__file__).with_name("dashboard.html").read_text(encoding="utf8")
    data = json.dumps(snapshot(), ensure_ascii=False).replace("<", "\\u003c")
    target = Path(__file__).with_name("officehub-report.html")
    target.write_text(template.replace("/*SNAPSHOT*/", data), encoding="utf8")
    print(target.as_uri())
