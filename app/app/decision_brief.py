"""Deterministic, evidence-backed summaries for QueryMind query results.

This module describes only values present in the returned rows. It does not infer
causation or ask an LLM to invent explanations.
"""
from collections import Counter
import math
from statistics import mean
from typing import Any


def build_decision_brief(
    question: str,
    rows: list[dict[str, Any]] | None,
    dataset_name: str,
    truncated: bool = False,
) -> dict[str, Any]:
    """Create a compact descriptive brief from already-authorized result rows."""
    if not rows:
        return {
            "status": "no_data",
            "title": "No result to summarize",
            "summary": "The query did not return rows for a decision brief.",
            "observations": [],
            "follow_up_questions": [],
            "limitations": ["No result rows were available for analysis."],
        }

    columns = list(dict.fromkeys(key for row in rows for key in row.keys()))
    observations: list[str] = []
    numeric_columns: list[str] = []
    categorical_columns: list[str] = []

    for column in columns:
        values = [row.get(column) for row in rows if row.get(column) is not None]
        numeric = [
            value for value in values
            if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))
        ]
        lowered = column.lower()
        identifier_like = lowered in {"id", "rowid"} or any(token in lowered for token in ("_id", " id", "code", "zip", "phone"))
        if numeric and len(numeric) == len(values) and not identifier_like:
            numeric_columns.append(column)
            observations.append(
                f"{column}: average {mean(numeric):,.2f}; range {min(numeric):,.2f} to {max(numeric):,.2f}."
            )
        elif values and all(isinstance(value, str) for value in values):
            distinct = set(values)
            if 1 < len(distinct) <= min(20, max(2, len(values) // 2)):
                categorical_columns.append(column)
                common_value, common_count = Counter(values).most_common(1)[0]
                observations.append(
                    f"{column}: '{common_value}' is the most frequent category ({common_count} of {len(values)} rows)."
                )

    observations = observations[:5]
    follow_ups: list[str] = []
    for metric in numeric_columns[:2]:
        for category in categorical_columns[:2]:
            follow_ups.append(f"Compare {metric} across {category}.")
    date_columns = [
        column for column in columns
        if any(token in column.lower() for token in ("date", "month", "year"))
    ]
    if numeric_columns and date_columns:
        follow_ups.append(f"Show how {numeric_columns[0]} changes over {date_columns[0]}.")

    limitations = [
        "These are descriptive observations from the returned rows, not proof of cause and effect."
    ]
    if truncated:
        limitations.append("The query result was truncated by the server row limit; aggregate the data before drawing conclusions.")

    return {
        "status": "ready",
        "title": "Evidence-backed decision brief",
        "summary": (
            f"The question returned {len(rows)} rows across {len(columns)} columns "
            f"from the {dataset_name} dataset."
        ),
        "observations": observations,
        "follow_up_questions": list(dict.fromkeys(follow_ups))[:4],
        "limitations": limitations,
        "source": {
            "dataset": dataset_name,
            "row_count": len(rows),
            "columns": columns,
            "question": question,
        },
    }
