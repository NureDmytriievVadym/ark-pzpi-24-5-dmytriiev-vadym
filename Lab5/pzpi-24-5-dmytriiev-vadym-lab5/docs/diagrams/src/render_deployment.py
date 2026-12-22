"""Render the Lab 5 deployment diagram as SVG."""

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


def render_deployment():
    W, H = 580, 500
    p = []
    # clients
    p.append(text(18, 24, "Клієнти", size=11.5, anchor="start", weight="bold"))
    p.append(box(14, 32, 130, 38, ["Браузер", "вебконсоль · Swagger UI"], fill="#eff6ff", stroke="#2563eb", size=9.2))
    p.append(box(152, 32, 130, 38, ["ESP32 Calure Timer", "Wi-Fi + BLE"], fill="#f0fdfa", stroke="#0f766e", size=9.2))
    p.append(box(290, 32, 130, 38, ["Host-симулятор", "calure_iot_sim"], fill="#f0fdfa", stroke="#0f766e", size=9.2))
    p.append(box(428, 32, 138, 38, ["Android", "(наступні випуски)"], fill="#ffffff", stroke="#94a3b8", size=9.2, dash="4 3"))
    # host boundary
    p.append(rect(12, 90, 556, 397, fill="#f8fafc", stroke="#334155", sw=1.6))
    p.append(text(24, 474, "Сервер розгортання: Docker Compose / локальний стенд", size=10.2, anchor="start", weight="bold", fill="#1f2937"))
    # clients -> nginx
    p.append(path([(75, 70), (75, 94), (130, 128)], sw=1.3))
    p.append(path([(205, 70), (205, 100), (180, 128)], sw=1.3))
    p.append(path([(335, 70), (335, 104), (230, 128)], sw=1.3))
    p.append(text(300, 84, "HTTPS / JSON", size=8.3, fill="#475569"))
    # docker components
    p.append(box(45, 128, 240, 48, ["Nginx (профіль tls)", "8080 HTTP · 8443 HTTPS · TLS 1.2+"], fill="#ffedd5", stroke="#c2410c", size=10.3))
    p.append(box(45, 200, 240, 50, ["api: FastAPI + Uvicorn :8000", "REST /api/v1 · /iot · вебконсоль /"], fill="#17223b", stroke="#17223b", size=9.8, color="#ffffff"))
    p.append(box(305, 128, 150, 48, ["certs", "server.crt, server.key"], fill="#fff7ed", stroke="#c2410c", size=9.5))
    p.append(box(305, 200, 165, 50, ["entrypoint.sh", "alembic upgrade head,", "seed_demo.py, uvicorn"], fill="#eff6ff", stroke="#2563eb", size=9.0))
    p.append(box(45, 285, 160, 48, ["db: PostgreSQL 18 :5432", "Alembic-міграції"], fill="#dcfce7", stroke="#15803d", size=9.6))
    p.append(box(305, 285, 160, 48, ["volume calure_backups", "JSON-копії + SHA-256"], fill="#fefce8", stroke="#a16207", size=9.6))
    p.append(box(35, 385, 170, 48, ["volume calure_pgdata", "дані PostgreSQL"], fill="#dcfce7", stroke="#15803d", size=9.6))
    p.append(box(305, 355, 250, 88, ["Локальний варіант без Docker", "deploy_local.sh:", "Uvicorn :8000 → PostgreSQL 18", "(вбудований кластер)"], fill="#ffffff", stroke="#64748b", size=9.7, dash="5 4"))
    # edges
    p.append(arrow(165, 176, 165, 200, sw=1.3))
    p.append(text(173, 193, "proxy_pass", size=8.6, anchor="start", fill="#475569"))
    p.append(path([(285, 152), (305, 152)], arrow=True, sw=1.3))
    p.append(text(295, 145, "TLS", size=8.5, fill="#475569"))
    p.append(path([(305, 225), (285, 225)], arrow=True, sw=1.3, dash="4 4"))
    p.append(arrow(125, 250, 125, 285, sw=1.3))
    p.append(text(133, 271, "SQL", size=8.7, anchor="start", fill="#475569"))
    p.append(arrow(115, 333, 115, 385, sw=1.3))
    p.append(text(123, 361, "дані", size=8.7, anchor="start", fill="#475569"))
    p.append(path([(240, 250), (240, 268), (345, 268), (345, 285)], arrow=True, sw=1.3))
    p.append(text(255, 263, "backups", size=8.7, anchor="start", fill="#475569"))
    return W, H, svg_doc(W, H, "\n".join(p))


def main() -> None:
    target = Path(__file__).resolve().parents[1]
    W, H, svg = render_deployment()
    (target / "deployment.svg").write_text(svg, encoding="utf-8")
    print(f"Written {target / 'deployment.svg'}")


if __name__ == "__main__":
    main()
