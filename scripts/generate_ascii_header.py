#!/usr/bin/env python3
"""Generate monochrome B&W ASCII Doraemon header SVGs (Light & Dark) for GitHub profile."""

from __future__ import annotations

from dataclasses import dataclass
import html
from pathlib import Path
from typing import Sequence, Tuple

FONT_STACK = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"
VIEWBOX_WIDTH = 860
VIEWBOX_HEIGHT = 178
PORTRAIT_WIDTH_CHARS = 29


@dataclass(frozen=True)
class MonochromePalette:
    mode: str
    primary: str
    secondary: str
    muted: str
    hairline: str
    shades: str


LIGHT_PALETTE = MonochromePalette(
    mode="light",
    primary="#1f2328",
    secondary="#57606a",
    muted="#8c959f",
    hairline="#d0d7de",
    shades="#11161c",
)

DARK_PALETTE = MonochromePalette(
    mode="dark",
    primary="#e6edf3",
    secondary="#8b949e",
    muted="#6e7681",
    hairline="#30363d",
    shades="#e6edf3",
)

# 12 rows x 29 monospace columns (odd width -> symmetric across center column 14).
# Aspect-calibrated for 11px monospace (char ~6.6px) at 12.5px line-height so the
# head contour renders as an authentic round Doraemon silhouette rather than an oval.
DORAEMON_ROWS: Sequence[Sequence[Tuple[str, str]]] = (
    (("         ", "primary"), (".---------.", "primary"), ("         ", "primary")),
    (("      ", "primary"), (".-'", "primary"), ("           ", "primary"), ("'-.", "primary"), ("      ", "primary")),
    (("    .'    ", "primary"), (".---.---.", "secondary"), ("    '.    ", "primary")),
    (
        ("   / ", "primary"),
        ("-[##", "shades"),
        ("/", "glint"),
        ("###]=[##", "shades"),
        ("/", "glint"),
        ("###]-", "shades"),
        (" \\   ", "primary"),
    ),
    (
        ("   |  ", "primary"),
        ("'#", "shades"),
        ("/", "glint"),
        ("####' '#", "shades"),
        ("/", "glint"),
        ("####'", "shades"),
        ("  |   ", "primary"),
    ),
    (
        ("   | ", "primary"),
        ("'--", "secondary"),
        ("     ", "primary"),
        ("(o)", "accent"),
        ("     ", "primary"),
        ("--'", "secondary"),
        (" |   ", "primary"),
    ),
    (
        ("   | ", "primary"),
        ("---", "secondary"),
        ("      ", "primary"),
        ("|", "primary"),
        ("      ", "primary"),
        ("---", "secondary"),
        (" |   ", "primary"),
    ),
    (
        ("   \\ ", "primary"),
        (".--", "secondary"),
        ("      ", "primary"),
        ("|", "primary"),
        ("      ", "primary"),
        ("--.", "secondary"),
        (" /   ", "primary"),
    ),
    (("    '.   ", "primary"), ("'-._____.-'", "primary"), ("   .'    ", "primary")),
    (("      ", "secondary"), ("[======", "secondary"), ("(o)", "accent"), ("======]", "secondary"), ("      ", "secondary")),
    (("     /   ", "secondary"), (".---------.", "muted"), ("   \\     ", "secondary")),
    (("    '    ", "muted"), ("'-._____.-'", "muted"), ("    '    ", "muted")),
)


def _esc(text: str) -> str:
    return html.escape(text, quote=False)


def _tone_attrs(tone: str, palette: MonochromePalette) -> str:
    if tone == "shades":
        return f'fill="{palette.shades}" font-weight="700"'
    if tone == "accent":
        return f'fill="{palette.primary}" font-weight="600"'
    if tone == "secondary":
        return f'fill="{palette.secondary}"'
    if tone == "muted" or tone == "glint":
        return f'fill="{palette.muted}"'
    return f'fill="{palette.primary}"'


def _render_portrait_lines(palette: MonochromePalette) -> str:
    x_pos = 37
    y_start = 22.0
    line_height = 12.5
    rendered_lines = []

    for idx, row in enumerate(DORAEMON_ROWS):
        row_len = sum(len(chunk) for chunk, _ in row)
        if row_len != PORTRAIT_WIDTH_CHARS:
            raise ValueError(f"Portrait row {idx} has {row_len} chars; expected {PORTRAIT_WIDTH_CHARS}.")
        y_pos = y_start + idx * line_height
        y_str = f"{y_pos:.1f}".rstrip("0").rstrip(".")
        tspans = "".join(
            f"<tspan {_tone_attrs(tone, palette)}>{_esc(chunk)}</tspan>"
            for chunk, tone in row
        )
        rendered_lines.append(
            f'    <text class="mono pre" x="{x_pos}" y="{y_str}" font-size="11" xml:space="preserve">{tspans}</text>'
        )

    return "\n".join(rendered_lines)


def build_svg(palette: MonochromePalette) -> str:
    title_id = f"doraemon-ascii-title-{palette.mode}"
    desc_id = f"doraemon-ascii-desc-{palette.mode}"
    portrait_block = _render_portrait_lines(palette)
    divider_dashes = "-" * 72

    tagline_segments = (
        ("Product Manager", palette.primary),
        (" \u00b7 ", palette.muted),
        ("User Behavior & Interaction", palette.primary),
        (" \u00b7 ", palette.muted),
        ("Small, Restrained Tools", palette.primary),
    )
    tagline_tspans = "".join(
        f'<tspan fill="{color}">{_esc(text)}</tspan>' for text, color in tagline_segments
    )

    meta_items = (
        "elijah.ac.cn",
        "hushwood.io",
        "@elijah7x",
        "elijah77.x@outlook.com",
    )
    sep_tspan = f'<tspan fill="{palette.muted}">  \u00b7  </tspan>'
    meta_tspans = sep_tspan.join(
        f'<tspan fill="{palette.secondary}">{_esc(item)}</tspan>' for item in meta_items
    )

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {VIEWBOX_WIDTH} {VIEWBOX_HEIGHT}" width="{VIEWBOX_WIDTH}" height="{VIEWBOX_HEIGHT}" role="img" aria-labelledby="{title_id} {desc_id}">
  <title id="{title_id}">elijah7x — Monochrome ASCII Doraemon Profile Header</title>
  <desc id="{desc_id}">Minimalist black-and-white ASCII portrait of Doraemon in Matrix sunglasses paired with elijah7x editorial profile metadata.</desc>
  <style>
    .mono {{
      font-family: {FONT_STACK};
      font-variant-ligatures: none;
    }}
    .pre {{
      white-space: pre;
    }}
    @keyframes cursor-blink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    .cursor {{
      animation: cursor-blink 1.2s steps(1) infinite;
    }}
    @media (prefers-reduced-motion: reduce) {{
      .cursor {{
        animation: none;
        opacity: 1;
      }}
    }}
  </style>

  <!-- Razor-thin 1px transparent hairline frame matching GitHub native borders -->
  <rect x="0.5" y="0.5" width="{VIEWBOX_WIDTH - 1}" height="{VIEWBOX_HEIGHT - 1}" rx="6" fill="none" stroke="{palette.hairline}" stroke-width="1" />
  <line x1="264.5" y1="22" x2="264.5" y2="156" stroke="{palette.hairline}" stroke-width="1" />

  <!-- Left: Monochrome B&W ASCII Doraemon in Matrix sunglasses -->
  <g aria-hidden="true">
{portrait_block}
  </g>

  <!-- Right: Editorial monochrome ASCII typography block -->
  <g>
    <text class="mono pre" x="288" y="38" font-size="10.5" letter-spacing="0.5" fill="{palette.muted}" xml:space="preserve">:: 4D-POCKET / HUSHWOOD ::</text>

    <text class="mono pre" x="288" y="74" xml:space="preserve"><tspan fill="{palette.muted}" font-size="17" font-weight="400">&gt;_ </tspan><tspan fill="{palette.primary}" font-size="25" font-weight="700" letter-spacing="-0.3">elijah7x</tspan></text>

    <text class="mono pre" x="288" y="101" font-size="11.5" xml:space="preserve">{tagline_tspans}<tspan class="cursor" fill="{palette.muted}">_</tspan></text>

    <text class="mono pre" x="288" y="122" font-size="11.5" fill="{palette.muted}" fill-opacity="0.55" xml:space="preserve">{divider_dashes}</text>

    <text class="mono pre" x="288" y="144" font-size="11.5" xml:space="preserve">{meta_tspans}</text>
  </g>
</svg>
"""


def main() -> None:
    assets_dir = Path(__file__).resolve().parent.parent / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    outputs = (
        (assets_dir / "doraemon-ascii-light.svg", LIGHT_PALETTE),
        (assets_dir / "doraemon-ascii-dark.svg", DARK_PALETTE),
    )
    for out_path, palette in outputs:
        out_path.write_text(build_svg(palette), encoding="utf-8")


if __name__ == "__main__":
    main()
