"""Dependency-free SVG charts for the TK3 report (bar, horizontal bar, stacked bar). Output is deterministic."""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

PALETTE = ("#2f6690", "#d97706", "#3a7d44", "#8e5ea2", "#6b7280")
FONT = "font-family=\"Helvetica, Arial, sans-serif\""


def _nice_max(value: float) -> float:
    """Round a maximum up to an axis-friendly value."""
    if value <= 0:
        return 1.0
    magnitude = 10 ** (len(str(int(value))) - 1)
    for step in (1, 2, 2.5, 5, 10):
        if value <= step * magnitude:
            return step * magnitude
    return 10 * magnitude


def _frame(width: int, height: int, title: str, note: str, body: str) -> str:
    """Wrap chart content in an SVG with title and note."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
            f'<rect width="{width}" height="{height}" fill="white"/>'
            f'<text x="20" y="26" font-size="16" font-weight="bold" {FONT}>{escape(title)}</text>'
            f'{body}'
            f'<text x="20" y="{height - 10}" font-size="10" fill="#444" {FONT}>{escape(note)}</text></svg>')


def bar_svg(path: Path, title: str, labels: list[str], values: list[float], *, ylabel: str = "", note: str = "",
            color: str = PALETTE[0], label_every: int = 1) -> None:
    """Single-series bar chart."""
    stacked_bar_svg(path, title, labels, {ylabel or "n": values}, ylabel=ylabel, note=note, colors=(color,),
                    label_every=label_every, legend=False)


def stacked_bar_svg(path: Path, title: str, labels: list[str], series: dict[str, list[float]], *, ylabel: str = "",
                    note: str = "", colors: tuple[str, ...] = PALETTE, label_every: int = 1, legend: bool = True) -> None:
    """Stacked bar chart with legend."""
    n = len(labels)
    left, top, bottom, right = 70, 50, 70, 20
    width = max(560, left + right + n * 22)
    height = 380
    plot_w, plot_h = width - left - right, height - top - bottom
    totals = [sum(s[i] for s in series.values()) for i in range(n)]
    ymax = _nice_max(max(totals) if totals else 1)
    step = plot_w / n
    parts = []
    for k in range(6):
        value = ymax * k / 5
        y = top + plot_h - plot_h * k / 5
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width - right}" y2="{y:.1f}" stroke="#ddd"/>'
                     f'<text x="{left - 6}" y="{y + 4:.1f}" font-size="10" text-anchor="end" {FONT}>{value:g}</text>')
    for i in range(n):
        base = 0.0
        for j, values in enumerate(series.values()):
            h = plot_h * values[i] / ymax
            parts.append(f'<rect x="{left + i * step + step * 0.12:.1f}" y="{top + plot_h - base - h:.1f}" '
                         f'width="{step * 0.76:.1f}" height="{h:.1f}" fill="{colors[j % len(colors)]}"/>')
            base += h
        if i % label_every == 0:
            parts.append(f'<text x="{left + i * step + step / 2:.1f}" y="{top + plot_h + 14}" font-size="9" '
                         f'text-anchor="end" transform="rotate(-45 {left + i * step + step / 2:.1f} {top + plot_h + 14})" '
                         f'{FONT}>{escape(str(labels[i]))}</text>')
    parts.append(f'<line x1="{left}" y1="{top + plot_h}" x2="{width - right}" y2="{top + plot_h}" stroke="#333"/>')
    if ylabel:
        parts.append(f'<text x="14" y="{top + plot_h / 2:.0f}" font-size="11" text-anchor="middle" '
                     f'transform="rotate(-90 14 {top + plot_h / 2:.0f})" {FONT}>{escape(ylabel)}</text>')
    if legend:
        for j, name in enumerate(series):
            x = width - right - 150
            y = top + 4 + j * 16
            parts.append(f'<rect x="{x}" y="{y - 9}" width="10" height="10" fill="{colors[j % len(colors)]}"/>'
                         f'<text x="{x + 14}" y="{y}" font-size="11" {FONT}>{escape(name)}</text>')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_frame(width, height, title, note, "".join(parts)), encoding="utf-8", newline="\n")


def hbar_svg(path: Path, title: str, labels: list[str], values: list[float], *, note: str = "",
             color: str = PALETTE[0]) -> None:
    """Horizontal bar chart; the label area follows label length."""
    n = len(labels)
    left, top, right = max(170, int(5.6 * max(map(len, map(str, labels)), default=0)) + 16), 44, 70
    row = 22
    width, height = left + 400 + right, top + n * row + 34
    vmax = _nice_max(max(values) if values else 1)
    plot_w = width - left - right
    parts = []
    for i, (label, value) in enumerate(zip(labels, values)):
        y = top + i * row
        w = plot_w * value / vmax
        parts.append(f'<text x="{left - 6}" y="{y + 14}" font-size="11" text-anchor="end" {FONT}>{escape(str(label))}</text>'
                     f'<rect x="{left}" y="{y + 2}" width="{w:.1f}" height="{row - 6}" fill="{color}"/>'
                     f'<text x="{left + w + 5:.1f}" y="{y + 14}" font-size="11" {FONT}>{value:g}</text>')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_frame(width, height, title, note, "".join(parts)), encoding="utf-8", newline="\n")


def heatmap_svg(path: Path, title: str, row_labels: list[str], col_labels: list[str], pct: list[list[float]],
                counts: list[list[int]], *, note: str = "") -> None:
    """Row-percentage heatmap; each cell prints the row percentage and the count. Darker blue = larger share."""
    left, top, cell_w, cell_h = max(330, int(6.3 * max(map(len, row_labels))) + 24), 60, 96, 26
    width = left + cell_w * len(col_labels) + 20
    height = top + cell_h * len(row_labels) + 40
    parts = []
    for j, label in enumerate(col_labels):
        parts.append(f'<text x="{left + j * cell_w + cell_w / 2}" y="{top - 10}" font-size="11" text-anchor="middle" {FONT}>{escape(label)}</text>')
    for i, label in enumerate(row_labels):
        y = top + i * cell_h
        parts.append(f'<text x="{left - 8}" y="{y + 17}" font-size="11" text-anchor="end" {FONT}>{escape(label)}</text>')
        for j in range(len(col_labels)):
            share = pct[i][j]
            shade = int(255 - 175 * min(share / 100, 1.0))
            ink = "white" if share > 55 else "#111"
            parts.append(f'<rect x="{left + j * cell_w}" y="{y}" width="{cell_w - 2}" height="{cell_h - 2}" fill="rgb({shade},{shade + 20 if shade < 235 else 255},255)"/>'
                         f'<text x="{left + j * cell_w + cell_w / 2 - 1}" y="{y + 17}" font-size="11" text-anchor="middle" fill="{ink}" {FONT}>{share:.0f}% ({counts[i][j]})</text>')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_frame(width, height, title, note, "".join(parts)), encoding="utf-8", newline="\n")
