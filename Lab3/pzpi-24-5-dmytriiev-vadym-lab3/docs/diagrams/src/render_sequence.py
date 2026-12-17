"""Render a UML sequence diagram for plan generation and approval as SVG."""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

WIDTH = 1420
HEIGHT = 1240
TOP = 34
PARTICIPANTS = [
    ("client", "Клієнт (Web / Android)", 130),
    ("api", "REST API (FastAPI)", 430),
    ("security", "JWT / RBAC", 700),
    ("planner", "Сервіс планування", 970),
    ("db", "PostgreSQL", 1260),
]
BOX_W = 230
BOX_H = 54
LIFE_TOP = 118
MESSAGES = [
    ("client", "api", "POST /teams/{id}/plans/generate", "sync"),
    ("api", "security", "decode JWT, перевірка ролі", "sync"),
    ("security", "api", "роль member / admin / owner", "return"),
    ("api", "planner", "generate_schedule(team_id, start_date, capacity)", "sync"),
    ("planner", "db", "SELECT tasks, task_dependencies, team_members", "sync"),
    ("db", "planner", "активні задачі та зв'язки", "return"),
    ("planner", "planner", "топологічне сортування, розрахунок пріоритетів,\nрозподіл часу за днями", "self"),
    ("planner", "api", "snapshot {entries, unscheduled, total_planned_minutes}", "return"),
    ("api", "db", "INSERT plans (version + 1), audit_logs; COMMIT", "sync"),
    ("db", "api", "PlanRead", "return"),
    ("api", "client", "201 Created: чернетка плану", "return"),
    ("client", "api", "POST /plans/{id}/approve", "sync"),
    ("api", "security", "перевірка ролі owner / admin", "sync"),
    ("security", "api", "доступ дозволено", "return"),
    ("api", "db", "UPDATE plans: попередній -> superseded,\nпоточний -> approved; INSERT audit_logs; COMMIT", "sync"),
    ("db", "api", "PlanRead (approved)", "return"),
    ("api", "client", "200 OK: план погоджено", "return"),
]

COLORS = {
    "bg": "#ffffff",
    "ink": "#182238",
    "muted": "#52span".replace("span", "475"),
    "line": "#cbd5e1",
    "box_fill": "#17223b",
    "box_stroke": "#17223b",
    "return": "#0f766e",
    "sync": "#1d4ed8",
}


def participant_x(key: str) -> int:
    for name, _, x in PARTICIPANTS:
        if name == key:
            return x
    raise KeyError(key)


def build_svg() -> str:
    parts: list[str] = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" font-family="DejaVu Sans, Arial, sans-serif">'
    )
    parts.append(f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{COLORS["bg"]}"/>')
    for key, label, x in PARTICIPANTS:
        parts.append(
            f'<rect x="{x - BOX_W / 2}" y="{TOP}" width="{BOX_W}" height="{BOX_H}" rx="8" '
            f'fill="{COLORS["box_fill"]}" stroke="{COLORS["box_stroke"]}"/>'
        )
        lines = label.split(" ")
        if len(label) > 24 and " " in label:
            split = label.rfind(" ", 0, len(label) // 2 + 4)
            lines = [label[:split], label[split + 1 :]]
        else:
            lines = [label]
        start_y = TOP + (BOX_H + 5) / 2 - (len(lines) - 1) * 8
        for index, line in enumerate(lines):
            parts.append(
                f'<text x="{x}" y="{start_y + index * 16}" text-anchor="middle" '
                f'font-size="13" font-weight="600" fill="#ffffff">{escape(line)}</text>'
            )
        parts.append(
            f'<line x1="{x}" y1="{TOP + BOX_H}" x2="{x}" y2="{HEIGHT - 34}" '
            f'stroke="{COLORS["line"]}" stroke-width="1.4" stroke-dasharray="7 6"/>'
        )
        parts.append(
            f'<rect x="{x - 7}" y="{LIFE_TOP - 8}" width="14" height="{HEIGHT - LIFE_TOP - 34}" '
            f'rx="3" fill="#e2e8f0" opacity="0.72"/>'
        )

    parts.append(
        f'<text x="24" y="26" font-size="13" font-weight="700" fill="{COLORS["ink"]}">'
        "UML-діаграма взаємодії: генерація та погодження плану задач</text>"
    )
    y = 190
    for src, dst, text, kind in MESSAGES:
        x1 = participant_x(src)
        x2 = participant_x(dst)
        if kind == "self":
            parts.append(
                f'<path d="M {x1} {y - 8} h 42 v 36 h -42" fill="none" stroke="{COLORS["sync"]}" stroke-width="1.7"/>'
            )
            parts.append(
                f'<polygon points="{x1},{y + 28} {x1 + 10},{y + 23} {x1 + 10},{y + 33}" fill="{COLORS["sync"]}"/>'
            )
            for i, line in enumerate(text.split("\n")):
                parts.append(
                    f'<text x="{x1 + 52}" y="{y + (i * 16)}" font-size="12" fill="{COLORS["ink"]}">{escape(line)}</text>'
                )
            y += 86
            continue
        color = COLORS["return"] if kind == "return" else COLORS["sync"]
        dash = ' stroke-dasharray="8 5"' if kind == "return" else ""
        parts.append(
            f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{color}" stroke-width="1.8"{dash}/>'
        )
        direction = 1 if x2 > x1 else -1
        arrow = (
            f'{x2},{y} {x2 - direction * 11},{y - 6} {x2 - direction * 11},{y + 6}'
        )
        parts.append(f'<polygon points="{arrow}" fill="{color}"/>')
        mid = (x1 + x2) / 2
        for index, line in enumerate(text.split("\n")):
            parts.append(
                f'<text x="{mid}" y="{y - 11 - (len(text.split(chr(10))) - 1 - index) * 15}" '
                f'text-anchor="middle" font-size="12" fill="{COLORS["ink"]}">{escape(line)}</text>'
            )
        y += 58
    parts.append("</svg>")
    return "\n".join(parts)


def main() -> None:
    target = Path(__file__).resolve().parents[1]
    svg = build_svg()
    (target / "sequence.svg").write_text(svg, encoding="utf-8")
    print(f"Written {target / 'sequence.svg'}")


if __name__ == "__main__":
    main()
