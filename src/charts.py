"""Dependency-free SVG charts for the notebook and GitHub README."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from html import escape
from pathlib import Path
from typing import Any


INK = "#202124"
MUTED = "#687076"
GRID = "#E5E7EB"
PALETTE = {
    "Organic": "#356AE6",
    "Referral": "#B7791F",
    "Paid Search": "#D65A31",
    "Partners": "#667C3E",
}


def _label_date(value: str) -> str:
    parsed = date.fromisoformat(value)
    return parsed.strftime("%b %d")


def _write_svg(path: Path, body: str, width: int, height: int) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img">{body}</svg>',
        encoding="utf-8",
    )
    return path


def conversion_trend(rows: list[dict[str, Any]], output_path: Path) -> Path:
    """Render weekly signup-to-paid conversion by acquisition channel."""
    width, height = 1000, 580
    left, right, top, bottom = 95, 55, 92, 85
    plot_w, plot_h = width - left - right, height - top - bottom
    weeks = sorted({row["week_start"] for row in rows})
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row["acquisition_channel"]].append(row)
    for values in grouped.values():
        values.sort(key=lambda item: item["week_start"])

    y_max = 0.35
    x_at = lambda index: left + index * plot_w / (len(weeks) - 1)
    y_at = lambda value: top + plot_h * (1 - value / y_max)

    parts = [
        f"<title>{escape('Weekly signup-to-paid conversion rate')}</title>",
        "<desc>Eight weekly observations for four acquisition channels. Paid Search declines while the other channels improve.</desc>",
        f'<rect width="{width}" height="{height}" fill="#FFFFFF"/>',
        f'<text x="{left}" y="34" font-family="system-ui,sans-serif" font-size="24" font-weight="700" fill="{INK}">Weekly signup-to-paid conversion rate</text>',
        f'<text x="{left}" y="61" font-family="system-ui,sans-serif" font-size="14" fill="{MUTED}">Share of weekly signups that became paid conversions · Apr 6–May 25, 2026</text>',
    ]

    for tick in range(0, 36, 5):
        value = tick / 100
        y = y_at(value)
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}" stroke="{GRID}"/>')
        parts.append(
            f'<text x="{left-14}" y="{y+5:.1f}" text-anchor="end" '
            f'font-family="ui-monospace,monospace" font-size="12" fill="{MUTED}">{tick}%</text>'
        )

    for index, week in enumerate(weeks):
        x = x_at(index)
        parts.append(
            f'<text x="{x:.1f}" y="{height-44}" text-anchor="middle" '
            f'font-family="system-ui,sans-serif" font-size="12" fill="{MUTED}">{_label_date(week)}</text>'
        )

    for channel in ("Organic", "Referral", "Paid Search", "Partners"):
        values = grouped[channel]
        color = PALETTE[channel]
        points = " ".join(
            f'{x_at(i):.1f},{y_at(row["paid_conversion_rate"]):.1f}'
            for i, row in enumerate(values)
        )
        dash = ' stroke-dasharray="8 5"' if channel == "Paid Search" else ""
        parts.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3"{dash}/>'
        )
        for i, row in enumerate(values):
            fill = "#FFFFFF" if channel == "Paid Search" else color
            parts.append(
                f'<circle cx="{x_at(i):.1f}" cy="{y_at(row["paid_conversion_rate"]):.1f}" '
                f'r="4" fill="{fill}" stroke="{color}" stroke-width="2"/>'
            )

    legend_x = left
    for channel in ("Organic", "Referral", "Paid Search", "Partners"):
        color = PALETTE[channel]
        dash = ' stroke-dasharray="8 5"' if channel == "Paid Search" else ""
        parts.append(f'<line x1="{legend_x}" y1="{height-15}" x2="{legend_x+30}" y2="{height-15}" stroke="{color}" stroke-width="3"{dash}/>')
        parts.append(f'<text x="{legend_x+38}" y="{height-10}" font-family="system-ui,sans-serif" font-size="13" fill="{INK}">{escape(channel)}</text>')
        legend_x += 205

    return _write_svg(output_path, "".join(parts), width, height)


def channel_bar_chart(
    rows: list[dict[str, Any]],
    output_path: Path,
    field: str,
    title: str,
    subtitle: str,
    value_suffix: str,
    value_scale: float = 1.0,
) -> Path:
    """Render a sorted horizontal comparison bar chart."""
    ordered = sorted(rows, key=lambda row: row[field], reverse=True)
    width, height = 1000, 500
    left, right, top, bottom = 200, 90, 100, 55
    plot_w, plot_h = width - left - right, height - top - bottom
    maximum = max(row[field] for row in ordered) * 1.12
    bar_h = 46
    gap = (plot_h - len(ordered) * bar_h) / (len(ordered) - 1)

    parts = [
        f"<title>{escape(title)}</title>",
        f"<desc>{escape(subtitle)}</desc>",
        f'<rect width="{width}" height="{height}" fill="#FFFFFF"/>',
        f'<text x="{left}" y="36" font-family="system-ui,sans-serif" font-size="24" font-weight="700" fill="{INK}">{escape(title)}</text>',
        f'<text x="{left}" y="64" font-family="system-ui,sans-serif" font-size="14" fill="{MUTED}">{escape(subtitle)}</text>',
    ]

    for index, row in enumerate(ordered):
        y = top + index * (bar_h + gap)
        value = row[field]
        bar_w = value / maximum * plot_w
        channel = row["acquisition_channel"]
        parts.append(f'<text x="{left-18}" y="{y+30}" text-anchor="end" font-family="system-ui,sans-serif" font-size="15" fill="{INK}">{escape(channel)}</text>')
        parts.append(f'<rect x="{left}" y="{y}" width="{plot_w}" height="{bar_h}" rx="5" fill="#F3F4F6"/>')
        parts.append(f'<rect x="{left}" y="{y}" width="{bar_w:.1f}" height="{bar_h}" rx="5" fill="{PALETTE[channel]}"/>')
        displayed_value = value * value_scale
        parts.append(f'<text x="{left+bar_w+12:.1f}" y="{y+30}" font-family="ui-monospace,monospace" font-size="14" font-weight="700" fill="{INK}">{displayed_value:.1f}{escape(value_suffix)}</text>')

    parts.append(f'<line x1="{left}" y1="{top-9}" x2="{left}" y2="{height-bottom+8}" stroke="{INK}" stroke-width="1"/>')
    return _write_svg(output_path, "".join(parts), width, height)


def build_all_charts(results: dict[str, Any], output_dir: Path) -> list[Path]:
    channels = results["channels"]
    paths = [
        conversion_trend(
            results["channel_weekly"], output_dir / "conversion_trend.svg"
        ),
        channel_bar_chart(
            channels,
            output_dir / "channel_conversion.svg",
            "paid_conversion_rate",
            "Signup-to-paid conversion by channel",
            "Weighted across eight complete weeks · Apr 6–May 25, 2026",
            "%",
            100.0,
        ),
        channel_bar_chart(
            channels,
            output_dir / "support_burden.svg",
            "tickets_per_100_signups",
            "Support tickets per 100 signups",
            "Weighted across eight complete weeks · lower is better",
            "",
        ),
    ]
    return paths
