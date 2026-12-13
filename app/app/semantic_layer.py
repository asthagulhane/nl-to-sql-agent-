"""Domain-aware, approved business definitions used by QueryMind prompts.

Definitions are static application policy, not model-generated instructions.
"""
from typing import Dict, List

DOMAIN_DEFINITIONS: Dict[str, Dict[str, Dict[str, str]]] = {
    "hr": {
        "engineering employee": {
            "description": "An employee who belongs to the Engineering department.",
            "sql_rule": "employees.department = 'Engineering'",
        },
        "high salary employee": {
            "description": "An employee whose salary is greater than 100000.",
            "sql_rule": "employees.salary > 100000",
        },
    },
    "retail": {
        "completed order": {
            "description": "An order recognized as completed for sales reporting.",
            "sql_rule": "orders.status = 'completed'",
        },
        "net revenue": {
            "description": "Revenue after item-level discounts, from completed orders.",
            "sql_rule": "SUM(order_items.quantity * order_items.unit_price * (1 - order_items.discount_pct)) joined to completed orders",
        },
        "gross margin": {
            "description": "Net item revenue less the product unit cost multiplied by quantity.",
            "sql_rule": "SUM(order_items.quantity * (order_items.unit_price * (1 - order_items.discount_pct) - products.unit_cost))",
        },
        "repeat customer": {
            "description": "A customer with more than one completed order.",
            "sql_rule": "GROUP BY customer_id HAVING COUNT(DISTINCT completed order_id) > 1",
        },
    },
    "finance": {
        "approved transaction": {
            "description": "A transaction approved for financial reporting.",
            "sql_rule": "transactions.status = 'approved'",
        },
        "operating expense": {
            "description": "An approved transaction representing an operating cost.",
            "sql_rule": "transactions.status = 'approved' and transactions.category in ('Software', 'Travel', 'Infrastructure', 'Training')",
        },
        "budget variance": {
            "description": "Actual approved spend minus the department budget for the same month.",
            "sql_rule": "monthly approved transaction amount minus department_budgets.budget_amount",
        },
    },
    "customer_ops": {
        "open ticket": {
            "description": "A support ticket that has not been resolved.",
            "sql_rule": "support_tickets.status in ('open', 'in_progress')",
        },
        "resolution time": {
            "description": "Elapsed hours to resolve a support ticket; only resolved tickets have a value.",
            "sql_rule": "AVG(support_tickets.resolution_hours) for resolved tickets",
        },
        "customer satisfaction": {
            "description": "Customer satisfaction measured on a one-to-five score for resolved tickets.",
            "sql_rule": "AVG(support_tickets.satisfaction_score) for resolved tickets",
        },
    },
}


def get_matching_definitions(question: str, domain: str = "hr") -> List[Dict[str, str]]:
    """Return approved business definitions matching the question."""
    normalized_question = question.lower()
    definitions = DOMAIN_DEFINITIONS.get(domain, DOMAIN_DEFINITIONS["hr"])
    matches: List[Dict[str, str]] = []

    for term, definition in definitions.items():
        if term.lower() in normalized_question:
            matches.append({
                "term": term,
                "description": definition["description"],
                "sql_rule": definition["sql_rule"],
            })
    return matches


def build_semantic_context(question: str, domain: str = "hr") -> str:
    """Build approved domain-specific business context for SQL generation."""
    matches = get_matching_definitions(question, domain)
    if not matches:
        return ""

    lines = [f"Approved business definitions for the {domain} domain:", ""]
    for definition in matches:
        lines.append(f"- {definition['term']}: {definition['description']}")
        lines.append(f"  Required SQL rule: {definition['sql_rule']}")
    lines.extend(["", "Use these approved definitions when applicable.", "Do not replace them with your own interpretation."])
    return "\n".join(lines)
