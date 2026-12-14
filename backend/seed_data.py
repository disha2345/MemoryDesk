"""
Synthetic customers with realistic past-ticket history.

Why this exists: the hackathon guide is explicit that realistic data is what
makes a memory demo land. Instead of starting every demo customer from zero,
we backfill 2-3 past tickets per customer into their Hindsight bank so the
FIRST live message in the demo already shows the agent recalling real history.
"""
import re
from typing import List

from hindsight_memory import ensure_bank, retain_ticket
from models import Customer

CUSTOMERS: List[Customer] = [
    Customer(id="maria-chen", name="Maria Chen", company="Acme Robotics", plan="Pro"),
    Customer(id="devon-wright", name="Devon Wright", company="Northwind Logistics", plan="Enterprise"),
    Customer(id="priya-iyer", name="Priya Iyer", company="Iyer Freelance Design", plan="Free"),
]

# Each entry is retained as its own memory so Hindsight can extract, link, and
# later consolidate facts across them (e.g. "Maria has had 2 sync issues").
PAST_TICKETS = {
    "maria-chen": [
        "Ticket #4821 (6 weeks ago): Maria Chen from Acme Robotics reported that "
        "her team's dashboard exports were timing out on datasets over 50k rows. "
        "Resolved by enabling async export mode for her workspace. Maria was "
        "frustrated because it blocked a board report deadline.",
        "Ticket #5010 (3 weeks ago): Maria asked how to give her new teammate "
        "'view only' access to the analytics workspace. Walked her through the "
        "roles panel. She mentioned Acme Robotics is scaling the data team from "
        "3 to 8 people this quarter.",
        "Ticket #5122 (5 days ago): Maria reported the async export from ticket "
        "#4821 is still occasionally slow (2-3 minutes) for their largest "
        "warehouse dataset. Flagged internally to engineering as a follow-up, "
        "no fix shipped yet. Maria is on the Pro plan and has asked before "
        "about Enterprise pricing for higher export limits.",
    ],
    "devon-wright": [
        "Ticket #3390 (2 months ago): Devon Wright, admin at Northwind Logistics "
        "(Enterprise plan, 40 seats), had an SSO login outage affecting the whole "
        "company for about 45 minutes. Root cause was an expired SAML "
        "certificate. Resolved by rotating the cert and Devon set a calendar "
        "reminder for next year's expiry.",
        "Ticket #3675 (1 month ago): Devon requested a custom SLA doc for "
        "Northwind's procurement team, since they're an Enterprise account. "
        "Sent over the standard Enterprise SLA template.",
        "Ticket #3810 (yesterday): Devon reported that a handful of Northwind "
        "warehouse users are getting intermittent SSO errors again, similar to "
        "the cert issue from ticket #3390 but not identical. Devon is worried "
        "about a repeat outage during their upcoming peak shipping season.",
    ],
    "priya-iyer": [
        "Ticket #1102 (3 weeks ago): Priya Iyer, a solo freelance designer on "
        "the Free plan, asked whether the Free tier supports more than 1 "
        "connected project. Explained the Free tier is capped at 1 project and "
        "pointed her to Pro plan pricing. Priya said budget is tight right now "
        "since she just went independent.",
        "Ticket #1180 (4 days ago): Priya asked how to export her single "
        "project's data before potentially switching tools, since she's still "
        "deciding whether to upgrade. Sent her the CSV export guide. She "
        "seemed price-sensitive and undecided about upgrading.",
    ],
}


def ticket_provenance(content: str) -> dict[str, str]:
    match = re.search(r"Ticket\s+(#\d+)(?:\s+\(([^)]*)\))?", content)
    if not match:
        return {"source": "Past support ticket"}
    provenance = {"source": f"Ticket {match.group(1)}"}
    if match.group(2):
        provenance["date"] = match.group(2).strip()
    return provenance


def run(force: bool = False) -> dict:
    """Create demo customers' banks and backfill their ticket history."""
    summary = {}
    for customer in CUSTOMERS:
        ensure_bank(customer.id, customer.name)
        tickets = PAST_TICKETS.get(customer.id, [])
        for ticket_text in tickets:
            provenance = ticket_provenance(ticket_text)
            retain_ticket(
                customer.id,
                ticket_text,
                context=provenance["source"],
                metadata=provenance,
            )
        summary[customer.id] = len(tickets)
    return summary


if __name__ == "__main__":
    import json

    print(json.dumps(run(), indent=2))
