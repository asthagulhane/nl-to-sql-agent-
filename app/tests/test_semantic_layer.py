from app.app.semantic_layer import (
    get_matching_definitions,
    build_semantic_context,
)


class TestSemanticLayer:

    def test_engineering_employee_definition_matches(self):
        matches = get_matching_definitions(
            "Show me engineering employee records"
        )
        assert len(matches) == 1
        assert matches[0]["term"] == "engineering employee"
        assert matches[0]["sql_rule"] == "employees.department = 'Engineering'"

    def test_high_salary_employee_definition_matches(self):
        matches = get_matching_definitions(
            "Show me every high salary employee"
        )
        assert len(matches) == 1
        assert matches[0]["term"] == "high salary employee"
        assert matches[0]["sql_rule"] == "employees.salary > 100000"

    def test_unrelated_question_returns_no_definition(self):
        matches = get_matching_definitions("Show me every department")
        assert matches == []

    def test_matching_is_case_insensitive(self):
        matches = get_matching_definitions(
            "SHOW ME ENGINEERING EMPLOYEE RECORDS"
        )
        assert len(matches) == 1
        assert matches[0]["term"] == "engineering employee"

    def test_semantic_context_contains_approved_rule(self):
        context = build_semantic_context(
            "Show me engineering employee records"
        )
        assert "Approved business definitions" in context
        assert "engineering employee" in context
        assert "employees.department = 'Engineering'" in context

    def test_semantic_context_empty_when_no_match(self):
        context = build_semantic_context("Show me every department")
        assert context == ""



def test_domain_specific_semantic_definitions_are_selected():
    from app.app.semantic_layer import build_semantic_context

    finance = build_semantic_context("Show approved transaction budget variance", domain="finance")
    retail = build_semantic_context("Calculate net revenue from completed order", domain="retail")
    support = build_semantic_context("Average customer satisfaction and resolution time", domain="customer_ops")

    assert "approved transaction" in finance
    assert "net revenue" in retail
    assert "customer satisfaction" in support



def test_domain_aliases_resolve_to_approved_business_definitions():
    from app.app.semantic_layer import get_matching_definitions

    retail = get_matching_definitions("Show sales after discounts", domain="retail")
    finance = get_matching_definitions("Compare budget vs actual", domain="finance")
    customer_ops = get_matching_definitions("Show average CSAT", domain="customer_ops")

    assert [item["term"] for item in retail] == ["net revenue"]
    assert [item["term"] for item in finance] == ["budget variance"]
    assert [item["term"] for item in customer_ops] == ["customer satisfaction"]
