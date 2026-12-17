"""Minimal iCalendar (RFC 5545 subset) import and export helpers."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.models import CalendarEvent


def _escape_ical(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace("\n", "\\n")
        .replace(",", "\\,")
        .replace(";", "\\;")
    )


def _format_utc(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def export_events(events: list[CalendarEvent]) -> str:
    """Serialize team events into an iCalendar document."""
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Calure//Study Planner//EN",
        "CALSCALE:GREGORIAN",
    ]
    for event in events:
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{event.external_uid or event.id}",
                f"DTSTAMP:{_format_utc(event.created_at)}",
                f"DTSTART:{_format_utc(event.starts_at)}",
                f"DTEND:{_format_utc(event.ends_at)}",
                f"SUMMARY:{_escape_ical(event.title)}",
            ]
        )
        if event.description:
            lines.append(f"DESCRIPTION:{_escape_ical(event.description)}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def _unfold(text: str) -> list[str]:
    result: list[str] = []
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.startswith((" ", "\t")) and result:
            result[-1] += line[1:]
        elif line.strip():
            result.append(line.strip())
    return result


def _parse_datetime(value: str) -> datetime | None:
    value = value.strip()
    try:
        if value.endswith("Z"):
            return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(
                tzinfo=timezone.utc
            )
        if "T" in value:
            parsed = datetime.strptime(value, "%Y%m%dT%H%M%S")
            return parsed.replace(tzinfo=timezone.utc)
        parsed_date = datetime.strptime(value, "%Y%m%d")
        return parsed_date.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def parse_events(ical_text: str) -> tuple[list[dict], int]:
    """Parse VEVENT blocks, returning valid events and a skipped counter."""
    events: list[dict] = []
    skipped = 0
    current: dict | None = None
    for line in _unfold(ical_text):
        upper = line.upper()
        if upper == "BEGIN:VEVENT":
            current = {}
            continue
        if upper == "END:VEVENT":
            if current is None:
                continue
            title = current.get("SUMMARY", "").strip()
            starts_at = _parse_datetime(current.get("DTSTART", ""))
            ends_at = _parse_datetime(current.get("DTEND", ""))
            if not title or starts_at is None or ends_at is None or ends_at <= starts_at:
                skipped += 1
            else:
                events.append(
                    {
                        "title": title,
                        "description": current.get("DESCRIPTION") or None,
                        "starts_at": starts_at,
                        "ends_at": ends_at,
                        "external_uid": current.get("UID") or str(uuid.uuid4()),
                    }
                )
            current = None
            continue
        if current is None or ":" not in line:
            continue
        key, value = line.split(":", 1)
        name = key.split(";", 1)[0].upper()
        if name in {"SUMMARY", "DTSTART", "DTEND", "DESCRIPTION", "UID"}:
            current[name] = value
    return events, skipped
