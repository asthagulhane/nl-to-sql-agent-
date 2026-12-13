"""Small-sample anomaly screening for authorized QueryMind result rows.

This is an exploratory signal only. It does not classify fraud, risk, or causation.
"""
from typing import Any
import math


def analyze_anomalies(
    rows: list[dict[str, Any]] | None,
    minimum_samples: int = 12,
    truncated: bool = False,
) -> dict[str, Any]:
    """Run deterministic one-dimensional Isolation Forest checks on numeric columns."""
    if not rows:
        return {
            "status": "insufficient_data",
            "method": "IsolationForest",
            "columns_analyzed": [],
            "flagged_count": 0,
            "anomalies": [],
            "caveat": "No result rows were available for anomaly screening.",
        }

    numeric_columns: dict[str, list[tuple[int, float]]] = {}
    for column in dict.fromkeys(key for row in rows for key in row):
        lowered = column.lower()
        if lowered in {"id", "rowid"} or any(token in lowered for token in ("_id", " id", "code", "zip", "phone")):
            continue
        values = [
            (index, float(row[column]))
            for index, row in enumerate(rows)
            if isinstance(row.get(column), (int, float))
            and not isinstance(row.get(column), bool)
            and math.isfinite(float(row[column]))
        ]
        if len(values) >= minimum_samples:
            numeric_columns[column] = values
            if len(numeric_columns) >= 10:
                break

    if not numeric_columns:
        return {
            "status": "insufficient_data",
            "method": "IsolationForest",
            "columns_analyzed": [],
            "flagged_count": 0,
            "anomalies": [],
            "caveat": f"At least {minimum_samples} numeric observations per metric are required.",
        }

    from sklearn.ensemble import IsolationForest

    anomalies: list[dict[str, Any]] = []
    for column, indexed_values in numeric_columns.items():
        values = [[value] for _, value in indexed_values]
        model = IsolationForest(
            n_estimators=100,
            contamination="auto",
            random_state=42,
        )
        model.fit(values)
        predictions = model.predict(values)
        scores = model.decision_function(values)
        for (row_index, value), prediction, score in zip(indexed_values, predictions, scores):
            if prediction == -1:
                anomalies.append({
                    "column": column,
                    "row_number": row_index + 1,
                    "value": value,
                    "anomaly_score": round(float(-score), 5),
                })

    anomalies.sort(key=lambda item: item["anomaly_score"], reverse=True)
    caveat = "Statistical outliers are investigation signals, not proof of fraud, error, or cause."
    if truncated:
        caveat += " The result was truncated, so this scan covers only the returned sample."

    return {
        "status": "signals_found" if anomalies else "no_signals",
        "method": "IsolationForest",
        "columns_analyzed": list(numeric_columns),
        "flagged_count": len(anomalies),
        "anomalies": anomalies[:10],
        "caveat": caveat,
    }
