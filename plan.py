"""Build the plan rows for the schule.dk sensor attributes."""

from __future__ import annotations

from typing import Any


def format_time(value: Any) -> str:
    """Return a time as HH:MM."""
    if not isinstance(value, str):
        return ""
    text = value.strip()
    return text[:5] if len(text) >= 5 else text


def _cell_text(unit: dict[str, Any] | None) -> str:
    """Join the lines of one unit into the cell text."""
    if not unit:
        return ""
    lines = unit.get("lines")
    if not isinstance(lines, list):
        return ""
    texts: list[str] = []
    for line in lines:
        if isinstance(line, dict):
            text = line.get("text")
        else:
            text = line
        texts.append("" if text is None else str(text))
    return "\n".join(texts)


def build_rows(plan: Any, intervals: Any) -> list[dict[str, Any]]:
    """Turn the plan response and the intervals into the row format."""
    if not isinstance(plan, dict) or not isinstance(intervals, list):
        return []

    weeks = plan.get("wochen")
    week: dict[str, Any] = {}
    if isinstance(weeks, list) and weeks and isinstance(weeks[0], dict):
        week = weeks[0]
    raw_days = week.get("tage")
    days: list[dict[str, Any]] = []
    if isinstance(raw_days, list):
        days = [day for day in raw_days if isinstance(day, dict)]

    rows: list[dict[str, Any]] = []
    for interval in intervals:
        if not isinstance(interval, dict) or interval.get("isPause"):
            continue
        interval_id = str(interval.get("id"))
        cells: list[str] = []
        for day in days:
            unit: dict[str, Any] | None = None
            units = day.get("units")
            if isinstance(units, list):
                for item in units:
                    if not isinstance(item, dict):
                        continue
                    if str(item.get("intervallId")) == interval_id:
                        unit = item
                        break
            cells.append(_cell_text(unit))
        rows.append(
            {
                "time": str(interval.get("name") or ""),
                "start": format_time(interval.get("startzeit")),
                "end": format_time(interval.get("endzeit")),
                "cells": cells,
                "subject_changes": {},
            }
        )
    return rows
