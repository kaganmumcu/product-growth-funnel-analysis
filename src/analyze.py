"""Load, validate, and analyze the synthetic product-growth dataset with SQLite."""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from pathlib import Path
from typing import Any, Iterable


INTEGER_FIELDS = (
    "signups",
    "activated_users",
    "paid_conversions",
    "support_tickets",
)
FLOAT_FIELDS = ("revenue_usd",)


def read_rows(csv_path: Path) -> list[dict[str, Any]]:
    """Read typed records from the project CSV."""
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    typed_rows: list[dict[str, Any]] = []
    for row in rows:
        typed = dict(row)
        for field in INTEGER_FIELDS:
            typed[field] = int(typed[field])
        for field in FLOAT_FIELDS:
            typed[field] = float(typed[field])
        typed_rows.append(typed)
    return typed_rows


def validate_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Run checks that could materially affect funnel-rate conclusions."""
    required = {
        "week_start",
        "acquisition_channel",
        *INTEGER_FIELDS,
        *FLOAT_FIELDS,
    }
    null_cells = sum(
        value in (None, "")
        for row in rows
        for key, value in row.items()
        if key in required
    )
    keys = [(row["week_start"], row["acquisition_channel"]) for row in rows]
    duplicate_keys = len(keys) - len(set(keys))
    invalid_funnel_rows = sum(
        not (
            row["signups"] >= row["activated_users"] >= row["paid_conversions"] >= 0
        )
        for row in rows
    )
    negative_numeric_rows = sum(
        any(row[field] < 0 for field in (*INTEGER_FIELDS, *FLOAT_FIELDS))
        for row in rows
    )
    weeks = sorted({row["week_start"] for row in rows})
    channels = sorted({row["acquisition_channel"] for row in rows})
    expected_grid_rows = len(weeks) * len(channels)

    checks = {
        "row_count": len(rows),
        "week_count": len(weeks),
        "channel_count": len(channels),
        "null_cells": null_cells,
        "duplicate_week_channel_keys": duplicate_keys,
        "invalid_funnel_rows": invalid_funnel_rows,
        "negative_numeric_rows": negative_numeric_rows,
        "complete_week_channel_grid": len(rows) == expected_grid_rows,
    }
    checks["passed"] = all(
        (
            checks["null_cells"] == 0,
            checks["duplicate_week_channel_keys"] == 0,
            checks["invalid_funnel_rows"] == 0,
            checks["negative_numeric_rows"] == 0,
            checks["complete_week_channel_grid"],
        )
    )
    return checks


def connect(rows: Iterable[dict[str, Any]], sql_path: Path) -> sqlite3.Connection:
    """Build the in-memory SQLite model and analytical views."""
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE growth (
            week_start TEXT NOT NULL,
            acquisition_channel TEXT NOT NULL,
            signups INTEGER NOT NULL,
            activated_users INTEGER NOT NULL,
            paid_conversions INTEGER NOT NULL,
            revenue_usd REAL NOT NULL,
            support_tickets INTEGER NOT NULL,
            PRIMARY KEY (week_start, acquisition_channel)
        )
        """
    )
    connection.executemany(
        "INSERT INTO growth VALUES (?, ?, ?, ?, ?, ?, ?)",
        [
            (
                row["week_start"],
                row["acquisition_channel"],
                row["signups"],
                row["activated_users"],
                row["paid_conversions"],
                row["revenue_usd"],
                row["support_tickets"],
            )
            for row in rows
        ],
    )
    connection.executescript(sql_path.read_text(encoding="utf-8"))
    return connection


def fetch(connection: sqlite3.Connection, query: str) -> list[dict[str, Any]]:
    return [dict(row) for row in connection.execute(query)]


def build_results(csv_path: Path, sql_path: Path) -> dict[str, Any]:
    rows = read_rows(csv_path)
    quality = validate_rows(rows)
    if not quality["passed"]:
        raise ValueError(f"Data-quality checks failed: {quality}")

    connection = connect(rows, sql_path)
    overall = fetch(connection, "SELECT * FROM overall_summary")[0]
    weekly = fetch(connection, "SELECT * FROM weekly_summary")
    channel_weekly = fetch(connection, "SELECT * FROM channel_weekly")
    channels = fetch(connection, "SELECT * FROM channel_summary")
    changes = fetch(connection, "SELECT * FROM channel_change")

    paid_search_last = next(
        row
        for row in channel_weekly
        if row["acquisition_channel"] == "Paid Search"
        and row["week_start"] == max(item["week_start"] for item in channel_weekly)
    )
    paid_search_change = next(
        row for row in changes if row["acquisition_channel"] == "Paid Search"
    )
    baseline_rate = paid_search_change["first_paid_conversion_rate"]
    modeled_paid = paid_search_last["signups"] * baseline_rate
    incremental_paid = modeled_paid - paid_search_last["paid_conversions"]
    revenue_per_paid = (
        paid_search_last["revenue_usd"] / paid_search_last["paid_conversions"]
    )

    return {
        "source": {
            "file": "data/demo_product_growth.csv",
            "synthetic": True,
            "date_start": min(row["week_start"] for row in rows),
            "date_end": max(row["week_start"] for row in rows),
        },
        "data_quality": quality,
        "overall": overall,
        "weekly": weekly,
        "channel_weekly": channel_weekly,
        "channels": channels,
        "channel_change": changes,
        "paid_search_recovery_scenario": {
            "week_start": paid_search_last["week_start"],
            "current_signups": paid_search_last["signups"],
            "current_paid_conversions": paid_search_last["paid_conversions"],
            "baseline_paid_conversion_rate": baseline_rate,
            "modeled_paid_conversions": modeled_paid,
            "incremental_paid_conversions": incremental_paid,
            "revenue_per_paid_conversion": revenue_per_paid,
            "modeled_incremental_weekly_revenue_usd": incremental_paid
            * revenue_per_paid,
            "note": "Mechanical scenario, not a causal forecast.",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("data/demo_product_growth.csv"))
    parser.add_argument("--sql", type=Path, default=Path("sql/analysis.sql"))
    parser.add_argument("--output", type=Path, default=Path("results/analysis_results.json"))
    args = parser.parse_args()

    results = build_results(args.data, args.sql)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(
        "Analysis complete: "
        f"{results['data_quality']['row_count']} rows, "
        f"{results['data_quality']['week_count']} weeks, "
        f"{results['data_quality']['channel_count']} channels."
    )
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
