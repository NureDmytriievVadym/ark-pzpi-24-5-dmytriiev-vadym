"""Render a compact, readable UML sequence diagram as SVG/PNG."""

from __future__ import annotations

from pathlib import Path

WIDTH = 620
TOP = 12
BOX_W = 140
BOX_H = 42
LIFE_TOP = 54
PARTICIPANTS = [
    ("client", ["Клієнт", "(Web / Android)"], 90),
    ("api", ["REST API", "(FastAPI)"], 240),
    ("planner", ["Сервіс", "планування"], 390),
    ("db", ["PostgreSQL", ""], 540),
]
MESSAGES = [
    ("client", "api", ["POST /teams/{id}/plans/generate"], "sync", 1),
    ("api", "api", ["перевірка JWT і ролі"], "self", 1),
    ("api", "planner", ["generate_schedule(team_id,", "start_date, capacity)"], "sync", 2),
    ("planner", "db", ["SELECT tasks, task_dependencies,", "team_members"], "sync", 2),
    ("db", "planner", ["задачі та зв'язки"], "return", 1),
    ("planner", "planner", ["пріоритетне сортування,", "розподіл часу за днями"], "self", 2),
    ("planner", "api", ["snapshot {entries, unscheduled,", "total_planned_minutes}"], "return", 2),
    ("api", "db", ["INSERT plans (version + 1),", "audit_logs; COMMIT"], "sync", 2),
    ("db", "api", ["PlanRead"], "return", 1),
    ("api", "client", ["201 Created: чернетка плану"], "return", 1),
    ("client", "api", ["POST /plans/{id}/approve"], "sync", 1),
    ("api", "api", ["перевірка ролі owner / admin"], "self", 1),
    ("api", "db", ["UPDATE plans: попередній → superseded,", "поточний → approved; INSERT audit_logs; COMMIT"], "sync", 2),
    ("db", "api", ["PlanRead (approved)"], "return", 1),
    ("api", "client", ["200 OK: план погоджено"], "return", 1),
]

COLORS = {
    "ink": "#182238",
    "muted": "#475569",
    "line": "#cbd5e1",
    "box_fill": "#17223b",
    "sync": "#1d4ed8",
    "return": "#0f766e",
}
FONT = "DejaVu Sans, Arial, sans-serif"


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def participant_x(key: str) -> int:
    for name, _, x in PARTICIPANTS:
        if name == key:
            return x
    raise KeyError(key)


def build_svg() -> tuple[str, int]:
    # calculate height
    y = 80
    rows = []
    for src, dst, lines, kind, nlines in MESSAGES:
        h = 46 if kind == "self" else (37 if nlines == 1 else 44)
        rows.append((src, dst, lines, kind, y))
        y += h
    height = y + 8
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" font-family="{FONT}">',
        f'<rect width="{WIDTH}" height="{height}" fill="#ffffff"/>',
    ]
    # lifelines
    for key, label, x in PARTICIPANTS:
        parts.append(f'<line x1="{x}" y1="{TOP+BOX_H}" x2="{x}" y2="{height-12}" stroke="{COLORS["line"]}" stroke-width="1.4" stroke-dasharray="6 5"/>')
        parts.append(f'<rect x="{x-6}" y="{LIFE_TOP+2}" width="12" height="{height-LIFE_TOP-18}" rx="3" fill="#e2e8f0" opacity="0.55"/>')
    # participant boxes
    for key, label, x in PARTICIPANTS:
        parts.append(f'<rect x="{x-BOX_W/2}" y="{TOP}" width="{BOX_W}" height="{BOX_H}" rx="7" fill="{COLORS["box_fill"]}"/>')
        lines = [s for s in label if s]
        lh = 15
        start_y = TOP + BOX_H/2 - (len(lines)-1)*lh/2 + 4
        for i, line in enumerate(lines):
            parts.append(f'<text x="{x}" y="{start_y+i*lh}" text-anchor="middle" font-size="12" font-weight="600" fill="#ffffff">{esc(line)}</text>')
    # messages
    for src, dst, lines, kind, y in rows:
        x1, x2 = participant_x(src), participant_x(dst)
        if kind == "self":
            color = COLORS["sync"] if src != "planner" else "#6d28d9"
            parts.append(f'<path d="M {x1} {y-10} h 28 v 26 h -28" fill="none" stroke="{color}" stroke-width="1.7"/>')
            parts.append(f'<polygon points="{x1+1},{y+8} {x1+11},{y+3} {x1+11},{y+13}" fill="{color}"/>')
            for i, line in enumerate(lines):
                parts.append(f'<text x="{x1+38}" y="{y+1+i*14}" font-size="11.2" fill="{COLORS["ink"]}">{esc(line)}</text>')
            continue
        color = COLORS["return"] if kind == "return" else COLORS["sync"]
        dash = ' stroke-dasharray="7 5"' if kind == "return" else ""
        parts.append(f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{color}" stroke-width="1.8"{dash}/>')
        direction = 1 if x2 > x1 else -1
        parts.append(f'<polygon points="{x2},{y} {x2-direction*11},{y-5} {x2-direction*11},{y+5}" fill="{color}"/>')
        mid = (x1 + x2) / 2
        n = len(lines)
        for i, line in enumerate(lines):
            baseline = y - 7 - (n - 1 - i) * 14
            parts.append(f'<text x="{mid}" y="{baseline}" text-anchor="middle" font-size="11.2" fill="{COLORS["ink"]}">{esc(line)}</text>')
    parts.append("</svg>")
    return "\n".join(parts), height


def main() -> None:
    target = Path(__file__).resolve().parents[1]
    svg, _ = build_svg()
    (target / "sequence.svg").write_text(svg, encoding="utf-8")
    print(f"Written {target / 'sequence.svg'}")


if __name__ == "__main__":
    main()
