"""Render the Lab 2 diagrams as SVG with readable typography and compact layout."""

from __future__ import annotations

import math
from html import escape
from pathlib import Path

FONT = "DejaVu Sans, Arial, sans-serif"


def svg_doc(width: int, height: int, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="{FONT}">\n'
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>\n{body}\n</svg>\n'
    )


def rect(x, y, w, h, fill="#ffffff", stroke="#334155", rx=8, sw=1.5, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'
    )


def text(x, y, s, size=12, fill="#111827", anchor="middle", weight="normal"):
    return (
        f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}">{escape(s)}</text>'
    )


def lines(x, y, arr, size=12, lh=None, **kw):
    lh = lh or round(size * 1.22, 1)
    total = (len(arr) - 1) * lh
    start = y - total / 2 + size * 0.35
    return "\n".join(text(x, start + i * lh, s, size=size, **kw) for i, s in enumerate(arr))


def left_lines(x, cy, arr, size=9.1, lh=12.4, fill="#1f2937"):
    total = (len(arr) - 1) * lh
    y = cy - total / 2 + size * 0.35
    return "\n".join(text(x, y + i * lh, s, size=size, anchor="start", fill=fill) for i, s in enumerate(arr))


def box(x, y, w, h, arr, fill="#ffffff", stroke="#334155", rx=8, size=12, sw=1.5,
        weight="normal", color="#111827", dash=None):
    parts = [rect(x, y, w, h, fill=fill, stroke=stroke, rx=rx, sw=sw, dash=dash),
             lines(x + w / 2, y + h / 2, arr, size=size, fill=color, weight=weight)]
    return "\n".join(parts)


def ellipse(cx, cy, rx, ry, arr, fill="#eef4ff", stroke="#2563eb", size=11.5, sw=1.5):
    return "\n".join([
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>',
        lines(cx, cy, arr, size=size),
    ])


def path(points, color="#475569", sw=1.4, dash=None, arrow=True):
    d = "M " + " L ".join(f"{p[0]} {p[1]}" for p in points)
    da = f' stroke-dasharray="{dash}"' if dash else ""
    out = [f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}"{da}/>']
    if arrow:
        (x1, y1), (x2, y2) = points[-2], points[-1]
        ang = math.atan2(y2 - y1, x2 - x1)
        L, Wd = 8, 4
        bx, by = x2 - L * math.cos(ang), y2 - L * math.sin(ang)
        px, py = -math.sin(ang) * Wd, math.cos(ang) * Wd
        out.append(f'<polygon points="{x2},{y2} {bx + px:.2f},{by + py:.2f} {bx - px:.2f},{by - py:.2f}" fill="{color}"/>')
    return "\n".join(out)


def arrow(x1, y1, x2, y2, color="#475569", sw=1.4, dash=None):
    return path([(x1, y1), (x2, y2)], color=color, sw=sw, dash=dash)


def curve(x1, y1, x2, y2, color="#475569"):
    c1x, c2x = x1 + 10, x2 - 10
    d = f"M {x1} {y1} C {c1x} {y1}, {c2x} {y2}, {x2} {y2}"
    out = [f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.25"/>']
    L, Wd = 7, 3.5
    out.append(f'<polygon points="{x2},{y2} {x2-L},{y2-Wd} {x2-L},{y2+Wd}" fill="{color}"/>')
    return "\n".join(out)


def actor(cx, top, label, size=12, color="#1f2937"):
    r = 7
    return "\n".join([
        f'<circle cx="{cx}" cy="{top + r}" r="{r}" fill="#ffffff" stroke="{color}" stroke-width="1.6"/>',
        f'<line x1="{cx}" y1="{top + 2*r}" x2="{cx}" y2="{top + 46}" stroke="{color}" stroke-width="1.6"/>',
        f'<line x1="{cx - 14}" y1="{top + 30}" x2="{cx + 14}" y2="{top + 30}" stroke="{color}" stroke-width="1.6"/>',
        f'<line x1="{cx}" y1="{top + 46}" x2="{cx - 12}" y2="{top + 64}" stroke="{color}" stroke-width="1.6"/>',
        f'<line x1="{cx}" y1="{top + 46}" x2="{cx + 12}" y2="{top + 64}" stroke="{color}" stroke-width="1.6"/>',
        lines(cx, top + 82, label, size=size, fill="#111827"),
    ])


def header(x, y, s, size=12.5, color="#1f2937"):
    return text(x, y, s, size=size, fill=color, anchor="start", weight="bold")


# ---------------------------------------------------------------- architecture
def architecture():
    W, H = 620, 475
    p = []
    p.append(rect(15, 12, 590, 72, fill="#f8fafc", stroke="#94a3b8", dash="5 4"))
    p.append(header(29, 31, "Клієнти · HTTPS / JSON", size=12))
    p.append(box(35, 40, 160, 34, ["Вебклієнт (браузер)"], fill="#dbeafe", stroke="#2563eb", size=12))
    p.append(box(225, 40, 155, 34, ["Android (Kotlin)"], fill="#dcfce7", stroke="#15803d", size=12))
    p.append(box(410, 40, 165, 34, ["ESP32 (C++, BLE)"], fill="#ffedd5", stroke="#c2410c", size=12))

    p.append(rect(15, 96, 460, 248, fill="#f8fbff", stroke="#2563eb", sw=1.6))
    p.append(header(28, 114, "Сервер (FastAPI)", size=12))
    p.append(box(125, 140, 300, 42, ["REST API /api/v1", "JWT · RBAC · OpenAPI"], fill="#ffffff", stroke="#2563eb", size=12.5))
    p.append(box(125, 202, 255, 42, ["Сервіси", "аудит · iCal · цикли"], fill="#ffffff", stroke="#2563eb", size=12.5))
    p.append(box(105, 278, 195, 42, ["SQLAlchemy 2.0", "ORM-моделі"], fill="#ffffff", stroke="#2563eb", size=12.5))
    p.append(box(320, 278, 125, 42, ["Alembic", "міграції"], fill="#f1f5f9", stroke="#64748b", size=12))

    p.append(box(495, 202, 110, 52, ["LLM-провайдер", "(зовнішній)"], fill="#fef3c7", stroke="#b45309", size=11.0))
    p.append(rect(15, 368, 460, 94, fill="#f8fdf8", stroke="#15803d", dash="5 4"))
    p.append(header(29, 386, "Дані", size=12))
    p.append(box(65, 398, 185, 44, ["PostgreSQL 18", "11 таблиць"], fill="#dcfce7", stroke="#15803d", size=12.5))
    p.append(box(280, 398, 180, 44, ["Об'єктне сховище", "документів"], fill="#f1f5f9", stroke="#64748b", size=12))

    p.append(path([(115, 74), (155, 108), (155, 140)]))
    p.append(path([(300, 74), (270, 108), (270, 140)]))
    p.append(path([(490, 74), (385, 108), (385, 140)]))
    p.append(arrow(275, 182, 275, 202))
    p.append(text(282, 196, "виклик", size=9.5, anchor="start", fill="#475569"))
    p.append(arrow(200, 244, 200, 278))
    p.append(text(208, 265, "транзакції", size=9.5, anchor="start", fill="#475569"))
    p.append(arrow(380, 220, 495, 220))
    p.append(text(432, 212, "витягування полів", size=8.6, fill="#475569"))
    p.append(path([(380, 236), (468, 236), (468, 420), (460, 420)]))
    p.append(text(476, 360, "файли", size=9.5, anchor="start", fill="#475569"))
    p.append(arrow(200, 320, 200, 398))
    p.append(text(208, 357, "SQL", size=9.5, anchor="start", fill="#475569"))
    p.append(path([(382, 320), (382, 372), (255, 372), (255, 398)], color="#64748b", sw=1.3, dash="2 3"))
    p.append(text(350, 365, "DDL", size=9.5, anchor="start", fill="#475569"))
    return W, H, svg_doc(W, H, "\n".join(p))


# --------------------------------------------------------------------- use case
def use_case():
    W, H = 625, 600
    p = []
    p.append(rect(116, 14, 320, 578, fill="#f7faff", stroke="#2563eb", sw=1.6))
    p.append(text(276, 36, "Calure Server (REST API)", size=13, weight="bold"))
    p.append(actor(62, 20, ["Гість"], size=11.5))
    p.append(actor(62, 122, ["Авторизований", "користувач"], size=11.5))
    p.append(actor(62, 282, ["Учасник", "команди"], size=11.5))
    p.append(actor(62, 462, ["Адміністратор", "власник команди"], size=11.5))

    ucs = [
        ("register", 64, ["Вхід / реєстрація"], 20),
        ("profile", 136, ["Профіль"], 20),
        ("teams", 184, ["Команди"], 20),
        ("tasks", 246, ["Задачі й залежності"], 20),
        ("calendar", 292, ["Календар, iCal"], 20),
        ("docs", 338, ["Документи й поля LLM"], 21),
        ("time", 386, ["Час і план/факт"], 20),
        ("plans", 442, ["Плани та їх погодження"], 20),
        ("members", 496, ["Учасники й ролі"], 20),
        ("audit", 546, ["Аудит"], 20),
    ]
    for key, cy, arr, ry in ucs:
        p.append(ellipse(276, cy, 136, ry, arr, fill="#eaf1fb", stroke="#2563eb", size=12))
    cymap = {k: cy for k, cy, _, _ in ucs}

    def connect(sx, sy, key):
        p.append(path([(sx, sy), (143, cymap[key])], color="#64748b", sw=1.2, arrow=False))

    connect(86, 72, "register")
    connect(86, 156, "profile")
    connect(86, 168, "teams")
    for k in ("tasks", "calendar", "docs", "time"):
        connect(86, 320, k)
    for k in ("plans", "members", "audit"):
        connect(86, 500, k)

    p.append(box(480, 308, 135, 62, ["LLM-сервіс", "(зовнішній)"], fill="#fef3c7", stroke="#b45309", size=11))
    p.append(path([(413, 336), (480, 336)], color="#b45309", sw=1.3, dash="5 4", arrow=True))
    p.append(path([(480, 350), (413, 350)], color="#b45309", sw=1.3, dash="5 4", arrow=True))
    p.append(text(447, 328, "дані /", size=8.5, fill="#92400e"))
    p.append(text(447, 364, "пропозиції", size=8.5, fill="#92400e"))
    return W, H, svg_doc(W, H, "\n".join(p))


# --------------------------------------------------------------------------- ER
def er():
    W, H = 510, 562
    p = []
    COLORS = {
        "identity": ("#dbeafe", "#2563eb"),
        "planning": ("#dcfce7", "#15803d"),
        "calendar": ("#ffedd5", "#c2410c"),
        "docs": ("#ede9fe", "#6d28d9"),
        "time": ("#e0f2fe", "#0369a1"),
    }

    def entity(x, y, w, name, rows, theme):
        fill, stroke = COLORS[theme]
        h = 19 + 15 * len(rows) + 6
        p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="#ffffff" stroke="{stroke}" stroke-width="1.5"/>')
        p.append(f'<path d="M {x} {y+19} L {x} {y+5} Q {x} {y} {x+5} {y} L {x+w-5} {y} Q {x+w} {y} {x+w} {y+5} L {x+w} {y+19} Z" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
        p.append(text(x + w / 2, y + 13.3, name, size=10.2, weight="bold"))
        for i, (key, attr) in enumerate(rows):
            cy = y + 19 + 7.5 + i * 15
            if key:
                p.append(text(x + 5, cy + 3.0, key, size=7.4, anchor="start", weight="bold", fill=stroke))
            p.append(f'<text x="{x + 34}" y="{cy + 3.0}" font-family="DejaVu Sans Mono, monospace" font-size="8.6" fill="#111827">{escape(attr)}</text>')

    entity(10, 20, 150, "users", [("PK", "id"), ("UQ", "email"), ("", "display_name"), ("", "locale"), ("", "timezone")], "identity")
    entity(10, 150, 150, "team_members", [("PK,FK", "team_id"), ("PK,FK", "user_id"), ("", "role")], "identity")
    entity(180, 20, 150, "teams", [("PK", "id"), ("FK", "owner_id"), ("", "name")], "identity")
    entity(180, 135, 150, "tasks", [("PK", "id"), ("FK", "team_id"), ("", "title"), ("", "status"), ("", "due_at")], "planning")
    entity(180, 260, 150, "task_dependencies", [("PK,FK", "task_id"), ("PK,FK", "depends_on_task_id")], "planning")
    entity(180, 340, 150, "plans", [("PK", "id"), ("FK", "team_id"), ("", "version"), ("", "status")], "planning")
    entity(350, 20, 150, "documents", [("PK", "id"), ("FK", "team_id"), ("", "filename"), ("", "status")], "docs")
    entity(350, 120, 150, "extracted_fields", [("PK", "id"), ("FK", "document_id"), ("", "field_type"), ("", "confidence"), ("", "status")], "docs")
    entity(350, 235, 150, "calendar_events", [("PK", "id"), ("FK", "team_id"), ("", "starts_at"), ("", "ends_at")], "calendar")
    entity(350, 335, 150, "time_sessions", [("PK", "id"), ("FK", "team_id"), ("FK", "task_id"), ("", "duration_seconds")], "time")
    entity(350, 435, 150, "audit_logs", [("PK", "id"), ("FK", "team_id"), ("", "entity_type"), ("", "action")], "time")

    # links
    p.append(path([(160, 46.5), (169, 46.5), (169, 61.5), (180, 61.5)], sw=1.25))
    p.append(arrow(60, 120, 60, 150, sw=1.25))
    p.append(path([(180, 75), (174, 75), (174, 185), (160, 185)], sw=1.25))
    p.append(arrow(255, 90, 255, 135, sw=1.25))
    p.append(arrow(255, 235, 255, 260, sw=1.25))
    p.append(path([(180, 88), (169, 88), (169, 365), (180, 365)], sw=1.25))
    p.append(curve(330, 35, 350, 61.5))
    p.append(curve(330, 45, 350, 276.5))
    p.append(curve(330, 55, 350, 376.5))
    p.append(curve(330, 65, 350, 476.5))
    p.append(arrow(425, 105, 425, 120, sw=1.25))

    # legend
    p.append(rect(10, 250, 150, 240, fill="#f8fafc", stroke="#94a3b8", dash="4 3", rx=6))
    p.append(text(85, 269, "Позначення", size=9.8, weight="bold"))
    items = [
        "PK – первинний ключ",
        "FK – зовнішній ключ",
        "UQ – унікальне значення",
        "Стрілка: батьківська",
        "таблиця → таблиця з FK",
    ]
    y = 286
    for s in items:
        p.append(text(18, y, s, size=8.0, anchor="start", fill="#334155"))
        y += 13.5
    chips = [("Ідентифікація", "identity"), ("Планування", "planning"), ("Календар", "calendar"), ("Документи", "docs"), ("Час і аудит", "time")]
    y = 368
    for label, th in chips:
        fill, stroke = COLORS[th]
        p.append(rect(18, y - 7, 10, 9, fill=fill, stroke=stroke, rx=2, sw=1))
        p.append(text(33, y, label, size=8.2, anchor="start", fill="#334155"))
        y += 16
    return W, H, svg_doc(W, H, "\n".join(p))


# ------------------------------------------------------------------ DB structure
def db_structure():
    W, H = 520, 490
    p = []
    THEMES = [("#dbeafe", "#2563eb"), ("#dcfce7", "#15803d"), ("#ffedd5", "#c2410c"),
              ("#ede9fe", "#6d28d9"), ("#e0f2fe", "#0369a1")]
    p.append(rect(15, 12, 490, 48, fill="#f1f5f9", stroke="#2563eb", sw=1.6))
    p.append(text(260, 32, "PostgreSQL 18 · calure", size=12.5, weight="bold"))
    p.append(text(260, 49, "11 таблиць · 8 перелічуваних типів · індекси PK/FK", size=9.6, fill="#475569"))

    def card(y, h, title, body_lines, theme):
        fill, stroke = THEMES[theme]
        p.append(f'<rect x="15" y="{y}" width="490" height="{h}" rx="6" fill="#ffffff" stroke="{stroke}" stroke-width="1.3"/>')
        p.append(f'<path d="M 21 {y} L 143 {y} L 143 {y+h} L 21 {y+h} Q 15 {y+h} 15 {y+h-6} L 15 {y+6} Q 15 {y} 21 {y} Z" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>')
        p.append(lines(79, y + h / 2, title, size=10.2, weight="bold"))
        p.append(left_lines(153, y + h / 2, body_lines, size=9.1, lh=12.4))

    card(72, 54, ["Ідентифікація", "та доступ"], [
        "users (PK id, UQ email) · teams (PK id, FK owner_id)",
        "team_members (PK team_id + user_id, role)",
    ], 0)
    card(134, 68, ["Планування"], [
        "tasks (PK id, FK team_id, status, due_at)",
        "task_dependencies (PK task_id + depends_on_task_id)",
        "plans (PK id, UQ team_id + version)",
    ], 1)
    card(210, 42, ["Календар"], [
        "calendar_events (PK id, FK team_id, starts_at, ends_at)",
    ], 2)
    card(260, 54, ["Документи та LLM"], [
        "documents (PK id, FK team_id, sha256, status)",
        "extracted_fields (PK id, FK document_id, source_quote, confidence)",
    ], 3)
    card(322, 54, ["Час і аудит"], [
        "time_sessions (PK id, FK task_id + user_id, duration_seconds)",
        "audit_logs (PK id, FK team_id + actor_id, action)",
    ], 4)
    p.append(rect(15, 388, 490, 86, fill="#fffbeb", stroke="#b45309", rx=6, sw=1.3))
    p.append(text(27, 407, "Основні обмеження", size=10.2, anchor="start", weight="bold", fill="#78350f"))
    cons = [
        "CHECK: ends_at > starts_at; duration_seconds ≥ 0; confidence ∈ [0; 1]; version ≥ 1",
        "UNIQUE: users.email; plans(team_id, version)",
        "ON DELETE: CASCADE для командних даних; RESTRICT / SET NULL для користувачів",
        "Індекси: зовнішні ключі та типові фільтри (team_id, status, due_at)",
    ]
    for i, s in enumerate(cons):
        p.append(text(27, 423 + i * 13.2, "• " + s, size=8.8, anchor="start", fill="#451a03"))
    return W, H, svg_doc(W, H, "\n".join(p))


def main() -> None:
    target = Path(__file__).resolve().parents[1]
    for name, func in (("architecture", architecture), ("use-case", use_case),
                       ("er", er), ("db-structure", db_structure)):
        _, _, svg = func()
        (target / f"{name}.svg").write_text(svg, encoding="utf-8")
        print(f"Written {target / (name + '.svg')}")


if __name__ == "__main__":
    main()
