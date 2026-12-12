"""Small dependency-free SVG chart helpers: line charts and horizontal bar charts.

The charts draw their own white background so they stay readable in GitHub's
dark mode.
"""

from __future__ import annotations

import math
from html import escape

PALETTE = ["#2563eb", "#dc2626", "#16a34a", "#d97706", "#7c3aed", "#0891b2", "#db2777"]
FONT = "font-family='-apple-system,Segoe UI,Helvetica,Arial,sans-serif'"


def _nice_ticks(lo: float, hi: float, n: int = 5) -> list[float]:
    if hi <= lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=10 * mag)
    start = math.floor(lo / step) * step
    ticks = []
    t = start
    while t <= hi + step * 1e-9:
        ticks.append(round(t, 10))
        t += step
    while ticks[-1] < hi - step * 1e-9:
        ticks.append(round(ticks[-1] + step, 10))
    return ticks


def _fmt(v: float) -> str:
    if abs(v) >= 1000:
        return f"{v:,.0f}"
    if abs(v) >= 100 or float(v).is_integer():
        return f"{v:.0f}"
    if abs(v) >= 10:
        return f"{v:.1f}"
    return f"{v:.2f}".rstrip("0").rstrip(".")


def _header(w: int, h: int, title: str, subtitle: str | None) -> list[str]:
    out = [
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'>",
        f"<rect width='{w}' height='{h}' fill='white'/>",
        f"<text x='20' y='30' font-size='18' font-weight='600' fill='#111' {FONT}>{escape(title)}</text>",
    ]
    if subtitle:
        out.append(f"<text x='20' y='50' font-size='12.5' fill='#555' {FONT}>{escape(subtitle)}</text>")
    return out


def line_chart(
    path: str,
    title: str,
    x: list[float],
    series: dict[str, list[float]],
    xlabel: str,
    ylabel: str,
    subtitle: str | None = None,
    y2: dict[str, list[float]] | None = None,
    y2label: str | None = None,
    logx: bool = False,
    ymin: float | None = 0,
    xticks: list[float] | None = None,
    xticklabels: list[str] | None = None,
    markers: bool = True,
    annotations: list[tuple[float, str]] | None = None,
) -> None:
    w, h = 860, 480
    left, right, top, bottom = 80, 80 if y2 else 30, 80 if subtitle else 60, 92
    pw, ph = w - left - right, h - top - bottom

    def fx(v: float) -> float:
        lo, hi = (math.log2(min(x)), math.log2(max(x))) if logx else (min(x), max(x))
        vv = math.log2(v) if logx else v
        return left + (vv - lo) / (hi - lo) * pw

    def axis(values: list[list[float]], floor: float | None):
        flat = [v for s in values for v in s if v is not None]
        lo = min(flat) if floor is None else min(floor, min(flat))
        hi = max(flat)
        pad = (hi - lo) * 0.08 or 1
        ticks = _nice_ticks(lo if floor is not None else lo - pad, hi + pad)
        return ticks[0], ticks[-1], ticks

    ylo, yhi, yticks = axis(list(series.values()), ymin)

    def fy(v: float, lo=ylo, hi=yhi) -> float:
        return top + ph - (v - lo) / (hi - lo) * ph

    out = _header(w, h, title, subtitle)
    for t in yticks:
        y = fy(t)
        out.append(f"<line x1='{left}' y1='{y:.1f}' x2='{left + pw}' y2='{y:.1f}' stroke='#e5e7eb'/>")
        out.append(f"<text x='{left - 8}' y='{y + 4:.1f}' font-size='12' text-anchor='end' fill='#444' {FONT}>{_fmt(t)}</text>")
    xt = xticks or (sorted(set(x)) if len(set(x)) <= 12 else _nice_ticks(min(x), max(x), 8))
    labels = xticklabels or [_fmt(v) for v in xt]
    for t, lab in zip(xt, labels):
        if min(x) <= t <= max(x):
            out.append(f"<text x='{fx(t):.1f}' y='{top + ph + 20}' font-size='12' text-anchor='middle' fill='#444' {FONT}>{escape(lab)}</text>")
    out.append(f"<line x1='{left}' y1='{top + ph}' x2='{left + pw}' y2='{top + ph}' stroke='#9ca3af'/>")
    out.append(f"<text x='{left + pw / 2}' y='{top + ph + 42}' font-size='13' text-anchor='middle' fill='#222' {FONT}>{escape(xlabel)}</text>")
    out.append(f"<text transform='translate(22 {top + ph / 2}) rotate(-90)' font-size='13' text-anchor='middle' fill='#222' {FONT}>{escape(ylabel)}</text>")

    for xa, label in annotations or []:
        X = fx(xa)
        out.append(f"<line x1='{X:.1f}' y1='{top}' x2='{X:.1f}' y2='{top + ph}' stroke='#9ca3af' stroke-dasharray='4 4'/>")
        out.append(f"<text x='{X + 5:.1f}' y='{top + 14}' font-size='11.5' fill='#555' {FONT}>{escape(label)}</text>")

    def draw(sers: dict[str, list[float]], mapy, start: int, dash: str = ""):
        for i, (name, ys) in enumerate(sers.items()):
            color = PALETTE[(start + i) % len(PALETTE)]
            pts = [(fx(a), mapy(b)) for a, b in zip(x, ys) if b is not None]
            d = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
            out.append(f"<polyline points='{d}' fill='none' stroke='{color}' stroke-width='2.2' {dash}/>")
            if markers and len(pts) <= 30:
                for px, py in pts:
                    out.append(f"<circle cx='{px:.1f}' cy='{py:.1f}' r='3.2' fill='{color}'/>")

    draw(series, fy, 0)
    names = list(series)
    if y2:
        lo2, hi2, t2 = axis(list(y2.values()), None)

        def fy2(v: float) -> float:
            return top + ph - (v - lo2) / (hi2 - lo2) * ph

        for t in t2:
            out.append(f"<text x='{left + pw + 8}' y='{fy2(t) + 4:.1f}' font-size='12' fill='#444' {FONT}>{_fmt(t)}</text>")
        out.append(f"<text transform='translate({w - 18} {top + ph / 2}) rotate(90)' font-size='13' text-anchor='middle' fill='#222' {FONT}>{escape(y2label or '')}</text>")
        draw(y2, fy2, len(series), "stroke-dasharray='6 4'")
        names += [f"{n} (right axis)" for n in y2]

    lx = left + 10
    ly = top + ph + 72
    for i, name in enumerate(names):
        color = PALETTE[i % len(PALETTE)]
        out.append(f"<rect x='{lx}' y='{ly - 9}' width='14' height='4' fill='{color}'/>")
        out.append(f"<text x='{lx + 20}' y='{ly - 4}' font-size='12' fill='#333' {FONT}>{escape(name)}</text>")
        lx += 30 + 7.2 * len(name)
    out.append("</svg>")
    with open(path, "w") as f:
        f.write("\n".join(out))


def bar_chart(
    path: str,
    title: str,
    items: list[tuple[str, float]],
    unit: str,
    subtitle: str | None = None,
    colors: list[str] | None = None,
    note: str | None = None,
) -> None:
    """Horizontal bars. `items` are (label, value); a label of "" leaves a gap."""
    bar_h, gap = 26, 10
    left = 20 + 7.4 * max(len(lab) for lab, _ in items)
    w = 860
    top = 80 if subtitle else 60
    h = top + len(items) * (bar_h + gap) + (50 if note else 30)
    pw = w - left - 30 - 7.5 * (len(unit) + 6)
    vmax = max(v for _, v in items) or 1
    out = _header(w, h, title, subtitle)
    y = top
    for i, (lab, v) in enumerate(items):
        if lab == "":
            y += gap
            continue
        color = colors[i] if colors else PALETTE[0]
        bw = max(1.0, v / vmax * pw)
        out.append(f"<text x='{left - 10}' y='{y + bar_h / 2 + 4.5:.1f}' font-size='13' text-anchor='end' fill='#222' {FONT}>{escape(lab)}</text>")
        out.append(f"<rect x='{left}' y='{y}' width='{bw:.1f}' height='{bar_h}' rx='3' fill='{color}'/>")
        out.append(f"<text x='{left + bw + 8:.1f}' y='{y + bar_h / 2 + 4.5:.1f}' font-size='13' fill='#111' {FONT}>{_fmt(v)} {escape(unit)}</text>")
        y += bar_h + gap
    if note:
        out.append(f"<text x='20' y='{h - 16}' font-size='11.5' fill='#666' {FONT}>{escape(note)}</text>")
    out.append("</svg>")
    with open(path, "w") as f:
        f.write("\n".join(out))
