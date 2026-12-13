"""Domain-aware, approved business definitions used by QueryMind prompts.

Definitions are static application policy, not model-generated instructions.
"""
from typing import Any, Dict, List

DOMAIN_DEFINITIONS: Dict[str, Dict[str, Dict[str, Any]]] = {
    "hr": {
        "engineering employee": {
            "description": "An employee who belongs to the Engineering department.",
            "aliases": ["engineering staff","engineers","engineering team"],
            "sql_rule": "employees.department = 'Engineering'",
        },
        "high salary employee": {
            "description": "An employee whose salary is greater than 100000.",
            "aliases": ["high-paid employee","top earners","highest paid employees"],
            "sql_rule": "employees.salary > 100000",
        },
    },
    "retail": {
        "completed order": {
            "description": "An order recognized as completed for sales reporting.",
            "aliases": ["completed orders","fulfilled orders"],
            "sql_rule": "orders.status = 'completed'",
        },
        "net revenue": {
            "description": "Revenue after item-level discounts, from completed orders.",
            "aliases": ["sales after discounts","revenue after discount"],
            "sql_rule": "SUM(order_items.quantity * order_items.unit_price * (1 - order_items.discount_pct)) joined to completed orders",
        },
        "gross margin": {
            "description": "Net item revenue less the product unit cost multiplied by quantity.",
            "aliases": ["gross profit","product margin"],
            "sql_rule": "SUM(order_items.quantity * (order_items.unit_price * (1 - order_items.discount_pct) - products.unit_cost))",
        },
        "repeat customer": {
            "description": "A customer with more than one completed order.",
            "aliases": ["returning customer","repeat buyers"],
            "sql_rule": "GROUP BY customer_id HAVING COUNT(DISTINCT completed order_id) > 1",
        },
    },
    "finance": {
        "approved transaction": {
            "description": "A transaction approved for financial reporting.",
            "aliases": ["approved transactions","posted transaction"],
            "sql_rule": "transactions.status = 'approved'",
        },
        "operating expense": {
            "description": "An approved transaction representing an operating cost.",
            "aliases": ["opex","operating costs"],
            "sql_rule": "transactions.status = 'approved' and transactions.category in ('Software', 'Travel', 'Infrastructure', 'Training')",
        },
        "budget variance": {
            "description": "Actual approved spend minus the department budget for the same month.",
            "aliases": ["budget vs actual","over budget"],
            "sql_rule": "monthly approved transaction amount minus department_budgets.budget_amount",
        },
    },
    "customer_ops": {
        "open ticket": {
            "description": "A support ticket that has not been resolved.",
            "aliases": ["open support ticket","unresolved ticket","pending support case"],
            "sql_rule": "support_tickets.status in ('open', 'in_progress')",
        },
        "resolution time": {
            "description": "Elapsed hours to resolve a support ticket; only resolved tickets have a value.",
            "aliases": ["time to resolve","ticket turnaround time"],
            "sql_rule": "AVG(support_tickets.resolution_hours) for resolved tickets",
        },
        "customer satisfaction": {
            "description": "Customer satisfaction measured on a one-to-five score for resolved tickets.",
            "aliases": ["csat","customer satisfaction score"],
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
        aliases = definition.get("aliases", [])
        if term.lower() in normalized_question or any(alias in normalized_question for alias in aliases):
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
