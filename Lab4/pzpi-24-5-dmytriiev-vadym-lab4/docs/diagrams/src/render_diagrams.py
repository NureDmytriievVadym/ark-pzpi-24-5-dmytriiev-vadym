"""Render the Lab 4 diagrams (use case and activity) as SVG."""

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


def box(x, y, w, h, arr, fill="#ffffff", stroke="#334155", rx=8, size=12, sw=1.5,
        weight="normal", color="#111827", dash=None):
    return "\n".join([rect(x, y, w, h, fill=fill, stroke=stroke, rx=rx, sw=sw, dash=dash),
                       lines(x + w / 2, y + h / 2, arr, size=size, fill=color, weight=weight)])


def ellipse(cx, cy, rx, ry, arr, fill="#eef4ff", stroke="#2563eb", size=11.5, sw=1.5):
    return "\n".join([
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>',
        lines(cx, cy, arr, size=size)])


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


def actor(cx, top, label, size=12, color="#1f2937"):
    r = 7
    return "\n".join([
        f'<circle cx="{cx}" cy="{top + r}" r="{r}" fill="#ffffff" stroke="{color}" stroke-width="1.6"/>',
        f'<line x1="{cx}" y1="{top + 2*r}" x2="{cx}" y2="{top + 46}" stroke="{color}" stroke-width="1.6"/>',
        f'<line x1="{cx - 14}" y1="{top + 30}" x2="{cx + 14}" y2="{top + 30}" stroke="{color}" stroke-width="1.6"/>',
        f'<line x1="{cx}" y1="{top + 46}" x2="{cx - 12}" y2="{top + 64}" stroke="{color}" stroke-width="1.6"/>',
        f'<line x1="{cx}" y1="{top + 46}" x2="{cx + 12}" y2="{top + 64}" stroke="{color}" stroke-width="1.6"/>',
        lines(cx, top + 82, label, size=size, fill="#111827")])


def render_use_case():
    W, H = 600, 500
    p = []
    p.append(rect(125, 14, 330, 470, fill="#f8fafc", stroke="#64748b", sw=1.6))
    p.append(text(290, 36, "Calure IoT Timer (ESP32 / Wokwi)", size=13, weight="bold"))
    # actors
    p.append(actor(52, 150, ["Власник", "таймера"], size=12))
    p.append(actor(548, 90, ["Адміністратор", "команди (Web)"], size=12))
    # use cases
    rows = [
        (68, ["Налаштувати Wi-Fi", "та адресу сервера"]),
        (114, ["Підключити пристрій", "за одноразовим кодом"]),
        (160, ["Змінити налаштування", "(Serial / BLE або сервер)"]),
        (206, ["Синхронізувати", "список задач"]),
        (252, ["Вибрати задачу", "енкодером"]),
        (298, ["Керувати таймером:", "старт / пауза / стоп"]),
        (344, ["Показати найближчий дедлайн", "і стан зв'язку"]),
        (390, ["Зберегти події", "в офлайн-журналі"]),
        (436, ["Надіслати журнал", "подій на сервер"]),
    ]
    for i, (cy, arr) in enumerate(rows):
        fill = "#eff6ff" if i in (0, 1, 2) else ("#fefce8" if i in (4, 5, 6) else "#f0fdfa")
        stroke = "#2563eb" if i in (0, 1, 2) else ("#a16207" if i in (4, 5, 6) else "#0f766e")
        p.append(ellipse(290, cy, 128, 21, arr, fill=fill, stroke=stroke, size=10.8))
    def connect(x1, y1, row_idx, side):
        cy = rows[row_idx][0]
        ex = 162 if side == 'left' else 418
        p.append(path([(x1, y1), (ex, cy)], color="#64748b", sw=1.25, arrow=False))
    # owner -> rows 0,2,4,5,6,7,8
    for idx in (0, 2, 4, 5, 6, 7, 8):
        connect(72, 218, idx, 'left')
    # admin -> rows 1,2
    for idx in (1, 2):
        connect(528, 124, idx, 'right')
    return W, H, svg_doc(W, H, "\n".join(p))


def render_activity():
    W, H = 550, 715
    p = []

    def diamond(cx, cy, w, h, arr, fill, stroke, size=10.2):
        pts = f"{cx},{cy-h/2} {cx+w/2},{cy} {cx},{cy+h/2} {cx-w/2},{cy}"
        p.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>')
        p.append(lines(cx, cy, arr, size=size))

    def dot(x, y, r=3):
        p.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#475569"/>')

    def edge(pts, label=None, lx=None, ly=None, dash=None, color="#475569", size=9.2):
        p.append(path(pts, color=color, sw=1.35, dash=dash, arrow=True))
        if label:
            p.append(text(lx if lx is not None else (pts[0][0]+pts[-1][0])/2,
                           ly if ly is not None else (pts[0][1]+pts[-1][1])/2 - 5,
                           label, size=size, fill="#475569"))

    # start
    p.append(f'<circle cx="255" cy="20" r="8" fill="#17223b"/>')
    # boot
    p.append(box(135, 36, 240, 40, ["Завантажити налаштування,", "журнал і список задач"], fill="#eff6ff", stroke="#2563eb", size=10.5))
    p.append(arrow(255, 28, 255, 36))
    # check network/token
    diamond(255, 100, 165, 46, ["Мережа і токен?"], "#fff7ed", "#c2410c")
    p.append(arrow(255, 76, 255, 80))
    # offline box left
    p.append(box(15, 78, 135, 42, ["Офлайн-режим:", "локальний кеш"], fill="#fef2f2", stroke="#b91c1c", size=9.8))
    p.append(path([(172, 100), (150, 100)], arrow=True, sw=1.35))
    p.append(text(160, 93, "ні", size=9))
    # sync box
    p.append(box(135, 136, 240, 42, ["GET /iot/tasks, heartbeat:", "оновити задачі й налаштування"], fill="#f0fdfa", stroke="#0f766e", size=10.2))
    p.append(arrow(255, 123, 255, 136))
    p.append(text(262, 131, "так", size=9, anchor="start"))
    # idle box
    p.append(box(110, 205, 320, 44, ["Показати задачу, дедлайн, час і статус"], fill="#f8fafc", stroke="#334155", size=10.8))
    p.append(arrow(255, 178, 255, 205))
    # offline -> idle
    p.append(path([(82, 120), (82, 225), (110, 225)], arrow=True, sw=1.35))
    # input diamond
    diamond(255, 292, 205, 58, ["Команда (Serial / BLE)", "або енкодер / кнопка"], "#fefce8", "#a16207")
    p.append(arrow(255, 249, 255, 265))
    # timer branch left
    p.append(box(15, 342, 135, 52, ["Старт / пауза /", "продовження; пауза –", "без активного часу"], fill="#ecfdf5", stroke="#0f766e", size=9.4))
    p.append(path([(162, 292), (82, 292), (82, 342)], arrow=True, sw=1.35))
    p.append(text(122, 285, "коротке", size=9))
    # rotate branch right
    p.append(box(365, 336, 170, 44, ["Вибрати іншу задачу", "(task_selected)"], fill="#fefce8", stroke="#a16207", size=9.8))
    p.append(path([(348, 292), (450, 292), (450, 336)], arrow=True, sw=1.35))
    p.append(text(399, 285, "обертання", size=9))
    # rotate back to idle top-right
    p.append(path([(535, 358), (543, 358), (543, 188), (388, 188), (388, 205)], arrow=True, sw=1.3, color="#64748b"))
    # stop branch center down
    p.append(box(155, 342, 200, 48, ["STOP: обчислити тривалість,", "додати timer_stopped у журнал"], fill="#f5f3ff", stroke="#6d28d9", size=9.5))
    p.append(arrow(255, 319, 255, 342))
    p.append(text(263, 332, "довге / STOP", size=9, anchor="start"))
    # save
    p.append(box(125, 405, 260, 42, ["Зберегти журнал у LittleFS,", "оновити дисплей і статус"], fill="#fff7ed", stroke="#c2410c", size=10.1))
    p.append(arrow(255, 390, 255, 405))
    # online diamond
    diamond(255, 480, 140, 42, ["Мережа?"], "#ecfeff", "#0f766e")
    p.append(arrow(255, 447, 255, 459))
    # push
    p.append(box(125, 512, 260, 42, ["POST /iot/events", "(для timer_stopped – сесія ESP32)"], fill="#f0fdfa", stroke="#0f766e", size=9.9))
    p.append(arrow(255, 501, 255, 512))
    p.append(text(262, 508, "так", size=9, anchor="start"))
    # result diamond
    diamond(255, 588, 160, 46, ["Відповідь", "200 OK?"], "#ecfeff", "#0f766e")
    p.append(arrow(255, 554, 255, 565))
    # mark box
    p.append(box(15, 630, 225, 46, ["accepted / duplicate → synced;", "rejected → зберегти причину"], fill="#ecfdf5", stroke="#047857", size=9.7))
    p.append(path([(175, 588), (125, 588), (125, 630)], arrow=True, sw=1.35))
    p.append(text(160, 581, "200 OK", size=9))
    # retry box
    p.append(box(305, 630, 220, 46, ["Залишити подію pending", "до наступної синхронізації"], fill="#fef2f2", stroke="#b91c1c", size=9.8))
    p.append(path([(335, 588), (415, 588), (415, 630)], arrow=True, sw=1.35))
    p.append(text(370, 581, "помилка", size=9))
    # online no -> retry
    p.append(path([(325, 480), (490, 480), (490, 630)], arrow=True, sw=1.35))
    p.append(text(345, 473, "ні", size=9))
    # return bus bottom-left: both mark & retry -> bottom line -> left -> up -> idle left
    p.append(path([(415, 676), (415, 696), (5, 696), (5, 238), (110, 238)], arrow=True, sw=1.3, color="#64748b"))
    p.append(path([(125, 676), (125, 696)], arrow=False, sw=1.3, color="#64748b"))
    dot(125, 696)
    # timer joins left bus at (5, 368)
    p.append(path([(15, 368), (5, 368)], arrow=False, sw=1.3, color="#64748b"))
    dot(5, 368)
    # shutdown dashed from idle to final node
    p.append(f'<circle cx="470" cy="274" r="7" fill="#ffffff" stroke="#17223b" stroke-width="2"/>')
    p.append(f'<circle cx="470" cy="274" r="4" fill="#17223b"/>')
    p.append(path([(430, 238), (450, 238), (450, 274), (463, 274)], arrow=True, sw=1.2, dash="4 4", color="#64748b"))
    p.append(text(470, 254, "вимкнення", size=8.3, fill="#475569"))

    return W, H, svg_doc(W, H, "\n".join(p))


def main() -> None:
    target = Path(__file__).resolve().parents[1]
    for name, func in (("use-case", render_use_case), ("activity", render_activity)):
        _, _, svg = func()
        (target / f"{name}.svg").write_text(svg, encoding="utf-8")
        print(f"Written {target / (name + '.svg')}")


if __name__ == "__main__":
    main()
