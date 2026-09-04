"""Create the canonical portable report artifact from validated analysis results."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


GENERATED_AT = "2026-09-04T09:00:00+03:00"


def pct(value: float, digits: int = 1) -> str:
    return f"{value * 100:.{digits}f}%"


def build_artifact(results: dict[str, Any]) -> dict[str, Any]:
    overall = results["overall"]
    weekly = results["weekly"]
    channels = results["channels"]
    changes = results["channel_change"]
    scenario = results["paid_search_recovery_scenario"]

    paid_summary = next(
        row for row in channels if row["acquisition_channel"] == "Paid Search"
    )
    paid_change = next(
        row for row in changes if row["acquisition_channel"] == "Paid Search"
    )
    first_week, last_week = weekly[0], weekly[-1]
    signup_growth = last_week["signups"] / first_week["signups"] - 1
    revenue_growth = last_week["revenue_usd"] / first_week["revenue_usd"] - 1

    source_file = {
        "id": "demo_data",
        "label": "Synthetic product-growth dataset",
        "path": "data/demo_product_growth.csv",
    }
    sources = [
        source_file,
        {
            "id": "weekly_query",
            "label": "Weekly funnel summary",
            "path": "sql/analysis.sql",
            "query": {
                "engine": "SQLite",
                "language": "sql",
                "executed_at": GENERATED_AT,
                "tables_used": ["growth", "weekly_summary"],
                "filters": [
                    "Eight complete weeks from 2026-04-06 through 2026-05-25",
                    "All four acquisition channels",
                    "No sampling or row exclusions",
                ],
                "metric_definitions": [
                    "Paid conversion rate = paid conversions / signups within the same week.",
                    "Tickets per 100 signups = support tickets / signups × 100.",
                ],
                "description": "Aggregates the complete funnel across channels for each week.",
                "sql": "SELECT week_start, signups, activated_users, paid_conversions, revenue_usd, support_tickets, activation_rate, paid_conversion_rate, tickets_per_100_signups FROM weekly_summary ORDER BY week_start;",
            },
        },
        {
            "id": "channel_weekly_query",
            "label": "Weekly channel funnel rates",
            "path": "sql/analysis.sql",
            "query": {
                "engine": "SQLite",
                "language": "sql",
                "executed_at": GENERATED_AT,
                "tables_used": ["growth", "channel_weekly"],
                "filters": [
                    "Eight complete weeks from 2026-04-06 through 2026-05-25",
                    "All four acquisition channels",
                    "No sampling or row exclusions",
                ],
                "metric_definitions": [
                    "Paid conversion rate = paid conversions / signups within the same channel-week.",
                    "Activation rate = activated users / signups within the same channel-week.",
                ],
                "description": "Calculates weekly funnel efficiency for every acquisition channel.",
                "sql": "SELECT week_start, acquisition_channel, signups, activated_users, paid_conversions, revenue_usd, support_tickets, activation_rate, paid_conversion_rate, revenue_per_signup, tickets_per_100_signups FROM channel_weekly ORDER BY week_start, acquisition_channel;",
            },
        },
        {
            "id": "channel_summary_query",
            "label": "Eight-week channel summary",
            "path": "sql/analysis.sql",
            "query": {
                "engine": "SQLite",
                "language": "sql",
                "executed_at": GENERATED_AT,
                "tables_used": ["growth", "channel_summary"],
                "filters": [
                    "Eight complete weeks from 2026-04-06 through 2026-05-25",
                    "All four acquisition channels",
                    "No sampling or row exclusions",
                ],
                "metric_definitions": [
                    "Rates are weighted: summed outcomes divided by summed signups; group averages are not averaged.",
                    "Revenue per signup = total channel revenue / total channel signups.",
                    "Tickets per 100 signups = total channel tickets / total channel signups × 100.",
                ],
                "description": "Compares weighted funnel efficiency and support burden across channels.",
                "sql": "SELECT acquisition_channel, signups, activated_users, paid_conversions, revenue_usd, support_tickets, activation_rate, paid_conversion_rate, revenue_per_signup, tickets_per_100_signups FROM channel_summary ORDER BY paid_conversion_rate DESC;",
            },
        },
        {
            "id": "channel_change_query",
            "label": "First-to-last-week channel changes",
            "path": "sql/analysis.sql",
            "query": {
                "engine": "SQLite",
                "language": "sql",
                "executed_at": GENERATED_AT,
                "tables_used": ["growth", "channel_change"],
                "filters": [
                    "Compares the complete weeks starting 2026-04-06 and 2026-05-25",
                    "All four acquisition channels",
                ],
                "metric_definitions": [
                    "Paid conversion change is last-week rate minus first-week rate, in percentage points.",
                    "Signup and ticket growth compare last-week counts with first-week counts.",
                ],
                "description": "Measures first-to-last-week changes by channel.",
                "sql": "SELECT acquisition_channel, first_signups, last_signups, signup_growth_rate, first_paid_conversion_rate, last_paid_conversion_rate, paid_conversion_change_pp, first_tickets, last_tickets, ticket_growth_rate FROM channel_change ORDER BY paid_conversion_change_pp;",
            },
        },
        {
            "id": "scenario_calculation",
            "label": "Paid Search recovery scenario",
            "path": "src/analyze.py",
            "query": {
                "engine": "Python",
                "language": "python",
                "executed_at": GENERATED_AT,
                "tables_used": ["growth", "channel_weekly", "channel_change"],
                "filters": [
                    "Paid Search only",
                    "Final week starting 2026-05-25",
                    "First-week paid conversion rate used as the recovery baseline",
                ],
                "metric_definitions": [
                    "Modeled paid conversions = final-week signups × first-week Paid Search conversion rate.",
                    "Incremental revenue = (modeled paid conversions − observed paid conversions) × final-week revenue per paid conversion.",
                ],
                "description": "Sizes a mechanical Paid Search recovery scenario; it is not a causal forecast.",
            },
        },
    ]

    title = "Product Growth Funnel: More Traffic, Less Conversion"
    executive_summary = f"""## Executive Summary

- **Growth is real but less efficient.** Weekly signups increased {pct(signup_growth)} and revenue increased {pct(revenue_growth)} from April 6 to May 25, while the all-channel paid conversion rate slipped from {pct(first_week['paid_conversion_rate'])} to {pct(last_week['paid_conversion_rate'])}.
- **Paid Search is the clear intervention point.** Its signups rose {pct(paid_change['signup_growth_rate'])}, yet paid conversions fell from 60 to 49; conversion dropped {abs(paid_change['paid_conversion_change_pp']):.1f} percentage points and support tickets rose {pct(paid_change['ticket_growth_rate'], 0)}.
- **Higher-quality channels offset the damage.** Referral and Partners converted {pct(next(row['paid_conversion_rate'] for row in channels if row['acquisition_channel'] == 'Referral'))} and {pct(next(row['paid_conversion_rate'] for row in channels if row['acquisition_channel'] == 'Partners'))} of signups across the period, versus {pct(paid_summary['paid_conversion_rate'])} for Paid Search.
- **Recommended action:** pause aggressive Paid Search scaling, inspect campaign and landing-page mix, and run a focused recovery test before reallocating budget permanently.
"""
    definitions = """## What the metrics mean

The dataset contains one row per **week × acquisition channel** for eight complete weeks. A signup is counted at acquisition; activation and paid conversion are downstream outcomes recorded in the same aggregate row. Rates are weighted from summed numerators and denominators, not averaged across weeks. Support burden is normalized as tickets per 100 signups.
"""
    deterioration = f"""## Paid Search volume grew while conversion deteriorated

**Paid Search diverged from every other channel.** Its weekly signup-to-paid rate fell from {pct(paid_change['first_paid_conversion_rate'])} to {pct(paid_change['last_paid_conversion_rate'])}. Referral improved by {next(row['paid_conversion_change_pp'] for row in changes if row['acquisition_channel'] == 'Referral'):.1f} points, while Organic and Partners also improved modestly. The line chart shows eight observations per channel, enough to distinguish a sustained decline from a one-week fluctuation.
"""
    deterioration_implication = """**So what:** Paid Search should be treated as a funnel-quality problem, not a demand-generation success. More traffic is entering, but a shrinking share reaches payment.
"""
    efficiency = f"""## Paid Search delivers the weakest unit economics

Across all eight weeks, Paid Search produced the lowest weighted paid conversion rate ({pct(paid_summary['paid_conversion_rate'])}) and the lowest revenue per signup (${paid_summary['revenue_per_signup']:.2f}). Partners led at {pct(channels[0]['paid_conversion_rate'])} conversion and ${channels[0]['revenue_per_signup']:.2f} revenue per signup.
"""
    support = f"""## Support demand reinforces the quality signal

Paid Search generated {paid_summary['tickets_per_100_signups']:.1f} tickets per 100 signups, compared with {next(row['tickets_per_100_signups'] for row in channels if row['acquisition_channel'] == 'Referral'):.1f} for Referral. The gap does not prove that support issues caused lower conversion, but it gives the team a concrete diagnostic path: review ticket themes alongside campaign, keyword, device, and landing-page cohorts.
"""
    scenario_text = f"""## A recovery scenario sizes the opportunity

If the final week's 530 Paid Search signups had converted at the channel's first-week rate ({pct(scenario['baseline_paid_conversion_rate'])}), the model produces about {scenario['modeled_paid_conversions']:.0f} paid conversions instead of 49—roughly {scenario['incremental_paid_conversions']:.0f} additional conversions and ${scenario['modeled_incremental_weekly_revenue_usd']:,.0f} in weekly revenue at the observed $200 per conversion.

**This is a mechanical scenario, not a forecast.** It assumes the earlier conversion rate and revenue per conversion are recoverable at the later traffic volume.
"""
    next_steps = """## Recommended next steps

1. **Stop scaling before diagnosing.** Hold Paid Search spend and traffic mix stable for one test cycle so the funnel can be measured cleanly.
2. **Segment the decline.** Add campaign, keyword, geography, device, landing page, and new-versus-returning fields; compare activation, payment, and ticket themes at the same grain.
3. **Run one recovery experiment.** Test the highest-volume weak cohort with a tighter message-to-landing-page match and predefine paid conversion as the primary metric, with support tickets per 100 signups as a guardrail.
4. **Protect efficient channels.** Preserve Referral and Partner capacity while testing Paid Search; their stronger conversion and revenue per signup currently support overall growth.
"""
    questions = """## Further questions

- Which Paid Search campaigns or keywords account for most of the conversion decline?
- Did the mix of devices, geographies, or landing pages change during May?
- What are the dominant Paid Search support-ticket themes, and do they appear before payment?
- Are acquisition costs different enough to change the channel ranking after CAC and margin are included?
"""
    caveats = """## Caveats and assumptions

- The data is synthetic and demonstrates an analytical workflow; it does not describe a real business.
- The table contains aggregate channel-week observations, so it cannot measure retention, user-level cohorts, statistical significance, or causal effects.
- Revenue is observed in the same weekly aggregate as paid conversions; no refund, margin, ad-spend, or lifetime-value data is available.
- The recovery scenario holds traffic volume and revenue per paid conversion constant and should be used only to size a testable opportunity.
"""

    artifact = {
        "surface": "report",
        "manifest": {
            "version": 1,
            "surface": "report",
            "title": title,
            "description": "A synthetic, reproducible funnel analysis for product stakeholders.",
            "generatedAt": GENERATED_AT,
            "cards": [],
            "charts": [
                {
                    "id": "conversion_trend",
                    "title": "Weekly signup-to-paid conversion rate",
                    "subtitle": "Eight weekly observations per channel · Apr 6–May 25, 2026",
                    "showDescription": True,
                    "type": "line",
                    "dataset": "channel_weekly",
                    "sourceId": "channel_weekly_query",
                    "encodings": {
                        "x": {"field": "week_start", "type": "temporal", "label": "Week"},
                        "y": {"field": "paid_conversion_rate", "type": "quantitative", "format": "percent", "label": "Paid conversion rate"},
                        "color": {"field": "acquisition_channel", "type": "nominal", "label": "Channel"},
                        "tooltip": [
                            {"field": "signups", "type": "quantitative", "format": "number", "label": "Signups"},
                            {"field": "paid_conversions", "type": "quantitative", "format": "number", "label": "Paid conversions"},
                        ],
                    },
                    "xAxisTitle": "Week starting",
                    "yAxisTitle": "Paid conversion rate",
                    "valueFormat": "percent",
                    "layout": "full",
                },
                {
                    "id": "channel_conversion",
                    "title": "Signup-to-paid conversion by channel",
                    "subtitle": "Weighted across eight complete weeks · higher is better",
                    "showDescription": True,
                    "type": "horizontalBar",
                    "dataset": "channels",
                    "sourceId": "channel_summary_query",
                    "encodings": {
                        "x": {"field": "acquisition_channel", "type": "nominal", "label": "Channel"},
                        "y": {"field": "paid_conversion_rate", "type": "quantitative", "format": "percent", "label": "Paid conversion rate"},
                        "tooltip": [
                            {"field": "signups", "type": "quantitative", "format": "number", "label": "Signups"},
                            {"field": "revenue_per_signup", "type": "quantitative", "format": "currency", "label": "Revenue per signup"},
                        ],
                    },
                    "xAxisTitle": "Channel",
                    "yAxisTitle": "Paid conversion rate",
                    "valueFormat": "percent",
                    "layout": "full",
                },
                {
                    "id": "support_burden",
                    "title": "Support tickets per 100 signups",
                    "subtitle": "Weighted across eight complete weeks · lower is better",
                    "showDescription": True,
                    "type": "horizontalBar",
                    "dataset": "channels",
                    "sourceId": "channel_summary_query",
                    "encodings": {
                        "x": {"field": "acquisition_channel", "type": "nominal", "label": "Channel"},
                        "y": {"field": "tickets_per_100_signups", "type": "quantitative", "format": "number", "label": "Tickets per 100 signups"},
                        "tooltip": [
                            {"field": "support_tickets", "type": "quantitative", "format": "number", "label": "Support tickets"},
                            {"field": "signups", "type": "quantitative", "format": "number", "label": "Signups"},
                        ],
                    },
                    "xAxisTitle": "Channel",
                    "yAxisTitle": "Tickets per 100 signups",
                    "valueFormat": "number",
                    "layout": "full",
                },
            ],
            "tables": [
                {
                    "id": "channel_table",
                    "title": "Channel funnel and efficiency summary",
                    "subtitle": "Weighted totals and rates across Apr 6–May 25, 2026",
                    "showDescription": True,
                    "dataset": "channels",
                    "sourceId": "channel_summary_query",
                    "density": "spacious",
                    "layout": "full",
                    "defaultSort": {"field": "paid_conversion_rate", "direction": "desc"},
                    "columns": [
                        {"field": "acquisition_channel", "label": "Channel", "type": "text"},
                        {"field": "signups", "label": "Signups", "type": "number", "format": "number", "align": "right"},
                        {"field": "activation_rate", "label": "Activation rate", "type": "percent", "format": "percent", "align": "right"},
                        {"field": "paid_conversion_rate", "label": "Paid conversion rate", "type": "percent", "format": "percent", "align": "right"},
                        {"field": "revenue_per_signup", "label": "Revenue / signup", "type": "currency", "format": "currency", "align": "right"},
                        {"field": "tickets_per_100_signups", "label": "Tickets / 100 signups", "type": "number", "format": "number", "align": "right"},
                    ],
                }
            ],
            "sources": sources,
            "blocks": [
                {"id": "title", "type": "markdown", "body": f"# {title}"},
                {"id": "executive_summary", "type": "markdown", "body": executive_summary, "sourceId": "demo_data"},
                {"id": "definitions", "type": "markdown", "body": definitions},
                {"id": "deterioration", "type": "markdown", "body": deterioration, "sourceId": "channel_change_query"},
                {"id": "conversion_trend_block", "type": "chart", "chartId": "conversion_trend", "layout": "full"},
                {"id": "deterioration_implication", "type": "markdown", "body": deterioration_implication},
                {"id": "efficiency", "type": "markdown", "body": efficiency, "sourceId": "channel_summary_query"},
                {"id": "channel_conversion_block", "type": "chart", "chartId": "channel_conversion", "layout": "full"},
                {"id": "support", "type": "markdown", "body": support, "sourceId": "channel_summary_query"},
                {"id": "support_burden_block", "type": "chart", "chartId": "support_burden", "layout": "full"},
                {"id": "table_intro", "type": "markdown", "body": "## The complete channel comparison\n\nThe table keeps the exact weighted metrics together for audit and comparison."},
                {"id": "channel_table_block", "type": "table", "tableId": "channel_table", "layout": "full"},
                {"id": "scenario", "type": "markdown", "body": scenario_text, "sourceId": "scenario_calculation"},
                {"id": "next_steps", "type": "markdown", "body": next_steps},
                {"id": "questions", "type": "markdown", "body": questions},
                {"id": "caveats", "type": "markdown", "body": caveats},
            ],
        },
        "snapshot": {
            "version": 1,
            "generatedAt": GENERATED_AT,
            "status": "fixture",
            "datasets": {
                "weekly": weekly,
                "channel_weekly": results["channel_weekly"],
                "channels": channels,
                "channel_change": changes,
                "overall": [overall],
                "scenario": [scenario],
            },
            "accessIssues": [],
        },
        "sources": sources,
    }
    return artifact


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, default=Path("results/analysis_results.json"))
    parser.add_argument("--output", type=Path, default=Path("report/artifact.json"))
    args = parser.parse_args()
    results = json.loads(args.results.read_text(encoding="utf-8"))
    artifact = build_artifact(results)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
    print(f"Saved canonical report artifact to {args.output}")


if __name__ == "__main__":
    main()
