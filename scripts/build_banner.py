"""Build assets/banner-dark.svg and assets/banner-light.svg.

Usage: python3 scripts/build_banner.py <folder with the IBM Plex Mono TTF files>
Needs fonttools. Text is outlined because GitHub blocks web fonts inside SVG images.
"""

import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

WIDTH, HEIGHT = 880, 300
SECONDS_PER_PROJECT = 3.2
LOOPS = 2
TREE_LEFT, TREE_RIGHT = 512, 844

THEMES = {
    "dark": {
        "background": "#0b1115", "border": "#24343a", "panel": "#0f181d", "text": "#e8efed",
        "muted": "#8fa3a3", "line": "#3a4f55", "accent": "#6cb6a4", "group": "#e0a458", "selected": "#1b3a37",
    },
    "light": {
        "background": "#f7f5ef", "border": "#d8d4c8", "panel": "#fffefa", "text": "#17211f",
        "muted": "#58666a", "line": "#b9beb6", "accent": "#12766a", "group": "#9a5a10", "selected": "#d5ebe5",
    },
}

GROUPS = [
    ("open source", [
        ("agent-manager", "Go", "Run your coding agents side by side."),
        ("stremio-mcp", "Python", "55 tools for AI agents to use Stremio."),
        ("runrack", "Go", "A live terminal board for CI runners."),
        ("homelab-dashboard", "Python", "Live metrics for a home server."),
    ]),
    ("community", [
        ("Hamitaperim", "Meetups", "Israeli tech meetups, 1,000+ members."),
    ]),
]


def load_fonts(folder):
    return {
        weight: TTFont(Path(folder) / f"IBMPlexMono-{weight}.ttf")
        for weight in ("Regular", "Medium", "SemiBold")
    }


def text_width(font, text, size):
    cmap, metrics = font.getBestCmap(), font["hmtx"]
    return sum(metrics[cmap[ord(char)]][0] for char in text) * size / font["head"].unitsPerEm


def outline(font, text, x, y, size, fill):
    scale = size / font["head"].unitsPerEm
    cmap, metrics, glyphs = font.getBestCmap(), font["hmtx"], font.getGlyphSet()
    pen = SVGPathPen(glyphs, ntos=lambda number: f"{number:.1f}".rstrip("0").rstrip("."))
    for char in text:
        name = cmap[ord(char)]
        glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, x, y)))
        x += metrics[name][0] * scale
    return f'<path fill="{fill}" d="{pen.getCommands()}"/>'


def tree(fonts, theme):
    parts, row_offsets, descriptions = [], [], []
    y = 62
    for group, projects in GROUPS:
        parts.append(f'<path fill="{theme["group"]}" d="M{TREE_LEFT} {y - 9}h10l-5 7z"/>')
        parts.append(outline(fonts["Medium"], group, TREE_LEFT + 20, y, 15, theme["group"]))
        for index, (name, language, description) in enumerate(projects):
            y += 32
            stem_end = y - 5 if index == len(projects) - 1 else y + 11
            parts.append(
                f'<path fill="none" stroke="{theme["line"]}" stroke-width="1.5" '
                f'd="M{TREE_LEFT + 5} {y - 21}V{stem_end}M{TREE_LEFT + 5} {y - 5}h12"/>'
            )
            parts.append(outline(fonts["Medium"], name, TREE_LEFT + 28, y, 16, theme["text"]))
            language_x = TREE_RIGHT - 10 - text_width(fonts["Regular"], language, 13)
            parts.append(outline(fonts["Regular"], language, language_x, y, 13, theme["muted"]))
            row_offsets.append(y)
            descriptions.append(description)
        y += 38
    return parts, row_offsets, descriptions


def animation_css(row_offsets):
    count = len(row_offsets)
    share = 100 / count
    duration = SECONDS_PER_PROJECT * count
    moves = []
    for index, offset in enumerate(row_offsets):
        shift = offset - row_offsets[0]
        end = (index + 1) * share
        hold = 100 if index == count - 1 else end - 2
        moves.append(f"{index * share:g}%,{hold:g}%{{transform:translateY({shift}px)}}")
    return (
        ".d{opacity:0}.d0{opacity:1}"
        "@media (prefers-reduced-motion:no-preference){"
        f".sel{{animation:move {duration:g}s ease-in-out {LOOPS}}}"
        f".cur{{animation:blink 1.2s step-end {round(duration * LOOPS / 1.2)}}}"
        + "".join(f".d{i}{{animation:show{i} {duration:g}s {LOOPS}}}" for i in range(count))
        + "@keyframes move{" + "".join(moves) + "}"
        "@keyframes blink{50%{opacity:0}}"
        + "".join(description_keyframes(i, share) for i in range(count))
        + "}"
    )


def description_keyframes(index, share):
    start, end = index * share, (index + 1) * share
    before = f"0%,{start - 0.01:g}%{{opacity:0}}" if index else ""
    after = f"{end:g}%,100%{{opacity:0}}" if end < 100 else ""
    return (
        f"@keyframes show{index}{{{before}"
        f"{start:g}%{{opacity:1;clip-path:inset(0 100% 0 0);animation-timing-function:steps(24)}}"
        f"{start + share * 0.32:g}%,{end - 0.01:g}%{{opacity:1;clip-path:inset(0 0 0 0)}}{after}}}"
    )


def build(theme, fonts):
    rows, row_offsets, descriptions = tree(fonts, theme)
    name = "Yoan Wainmann"
    cursor_x = 40 + text_width(fonts["SemiBold"], name, 46) + 8
    prompt_y = 236
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-labelledby="title">',
        '<title id="title">Yoan Wainmann, full-stack engineer and team lead in Tel Aviv</title>',
        f"<style>{animation_css(row_offsets)}</style>",
        f'<rect x=".5" y=".5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="12" fill="{theme["background"]}" stroke="{theme["border"]}"/>',
        f'<path fill="{theme["panel"]}" d="M488 1h380a11 11 0 0 1 11 11v276a11 11 0 0 1-11 11H488z"/>',
        f'<path stroke="{theme["border"]}" d="M488.5 1v298"/>',
        outline(fonts["SemiBold"], name, 40, 104, 46, theme["text"]),
        f'<rect class="cur" x="{cursor_x:.1f}" y="68" width="22" height="40" rx="2" fill="{theme["accent"]}"/>',
        outline(fonts["Regular"], "Full-stack engineer and team lead", 41, 146, 18, theme["text"]),
        outline(fonts["Regular"], "Tel Aviv", 41, 172, 18, theme["muted"]),
        f'<path fill="none" stroke="{theme["accent"]}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M42 {prompt_y - 11}l6 6-6 6"/>',
        f'<g class="sel"><rect x="{TREE_LEFT + 20}" y="{row_offsets[0] - 20}" width="{TREE_RIGHT - TREE_LEFT - 20}" height="29" rx="5" fill="{theme["selected"]}"/>'
        f'<rect x="{TREE_LEFT + 20}" y="{row_offsets[0] - 20}" width="3" height="29" rx="1.5" fill="{theme["accent"]}"/></g>',
        *rows,
    ]
    for index, description in enumerate(descriptions):
        parts.append(f'<g class="d d{index}">{outline(fonts["Regular"], description, 60, prompt_y, 16, theme["accent"])}</g>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    fonts = load_fonts(sys.argv[1])
    assets = Path(__file__).resolve().parent.parent / "assets"
    for theme_name, theme in THEMES.items():
        (assets / f"banner-{theme_name}.svg").write_text(build(theme, fonts), encoding="utf-8")
