#!/usr/bin/env python3
"""Generate deterministic brand assets for mhkim's journal (D:\\blog\\static\\).

Uses Pillow to produce:
  - favicon.svg
  - favicon.ico (16x16, 32x32, 48x48)
  - favicon-16x16.png
  - favicon-32x32.png
  - apple-touch-icon.png (180x180)
  - og-image.png (1200x630)
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = REPO_ROOT / "static"

BG_DARK = (29, 30, 32, 255)       # #1d1e20
BG_OG = (22, 24, 29, 255)         # #16181d
SURFACE_ICON = (31, 41, 55, 255)  # #1f2937
FG_LIGHT = (241, 245, 249, 255)   # #f1f5f9
FG_MUTED = (203, 213, 225, 255)   # #cbd5e1
FG_SUB = (148, 163, 184, 255)     # #94a3b8
BLUE_ACCENT = (96, 165, 250, 255) # #60a5fa
BLUE_BAR = (59, 130, 246, 255)    # #3b82f6
GRID_LINE = (42, 48, 60, 255)
BORDER_BLUE = (59, 130, 246, 110)

FONT_MONO_CANDIDATES = [
    r"C:\Windows\Fonts\consolab.ttf",
    r"C:\Windows\Fonts\courbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
]
FONT_SANS_BOLD_CANDIDATES = [
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\malgunbd.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
FONT_KO_CANDIDATES = [
    r"C:\Windows\Fonts\malgun.ttf",
    r"C:\Windows\Fonts\malgunbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in candidates:
        if Path(p).is_file():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def render_monogram_icon(size: int) -> Image.Image:
    """Render rounded square 'mk' monogram icon at high resolution then downsample."""
    scale = 4
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    radius = int(s * 0.22)
    draw.rounded_rectangle([0, 0, s - 1, s - 1], radius=radius, fill=BG_DARK)
    if size >= 32:
        border_w = max(2, int(s * 0.03))
        draw.rounded_rectangle(
            [border_w // 2, border_w // 2, s - 1 - border_w // 2, s - 1 - border_w // 2],
            radius=radius,
            outline=BORDER_BLUE,
            width=border_w,
        )

    font_size = int(s * 0.50)
    font = load_font(FONT_MONO_CANDIDATES, font_size)

    m_bbox = draw.textbbox((0, 0), "m", font=font)
    k_bbox = draw.textbbox((0, 0), "k", font=font)
    m_w = m_bbox[2] - m_bbox[0]
    k_w = k_bbox[2] - k_bbox[0]
    gap = int(s * 0.025)
    total_w = m_w + gap + k_w
    text_h = max(m_bbox[3] - m_bbox[1], k_bbox[3] - k_bbox[1])

    x = (s - total_w) // 2
    y = int((s - text_h) * 0.40) - m_bbox[1]

    draw.text((x, y), "m", font=font, fill=FG_LIGHT)
    draw.text((x + m_w + gap, y), "k", font=font, fill=BLUE_ACCENT)

    bar_h = max(2, int(s * 0.065))
    bar_margin = int(s * 0.18)
    bar_y = int(s * 0.78)
    draw.rounded_rectangle(
        [bar_margin, bar_y, s - bar_margin, bar_y + bar_h],
        radius=bar_h // 2,
        fill=BLUE_BAR,
    )

    return img.resize((size, size), Image.Resampling.LANCZOS)


def render_favicon_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="mhkim's journal">
  <rect x="2" y="2" width="60" height="60" rx="14" fill="#1d1e20" stroke="#3b82f6" stroke-opacity="0.45" stroke-width="2"/>
  <text x="12" y="42" font-family="ui-monospace, 'JetBrains Mono', Consolas, monospace" font-size="29" font-weight="800" fill="#f1f5f9">m</text>
  <text x="34" y="42" font-family="ui-monospace, 'JetBrains Mono', Consolas, monospace" font-size="29" font-weight="800" fill="#60a5fa">k</text>
  <rect x="13" y="49" width="38" height="4" rx="2" fill="#3b82f6"/>
</svg>
"""


def render_og_image() -> Image.Image:
    w, h = 1200, 630
    img = Image.new("RGBA", (w, h), BG_OG)
    draw = ImageDraw.Draw(img)

    # Subtle background grid
    step = 48
    for x in range(0, w, step):
        draw.line([(x, 0), (x, h)], fill=GRID_LINE, width=1)
    for y in range(0, h, step):
        draw.line([(0, y), (w, y)], fill=GRID_LINE, width=1)

    # Soft blue glow orb in upper-right
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    for r, alpha in [(290, 14), (220, 22), (150, 28)]:
        cx, cy = 1010, 140
        gdraw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(59, 130, 246, alpha))
    img = Image.alpha_composite(img, glow)
    draw = ImageDraw.Draw(img)

    # Outer accent border
    draw.rectangle([28, 28, w - 28, h - 28], outline=(55, 65, 81, 180), width=2)
    draw.rectangle([28, 28, w - 28, 34], fill=BLUE_BAR)

    # Top-left icon badge + domain
    badge = render_monogram_icon(74)
    img.paste(badge, (76, 82), badge)
    font_domain = load_font(FONT_MONO_CANDIDATES, 28)
    draw.text((170, 102), "hoo5886.github.io", font=font_domain, fill=BLUE_ACCENT)

    # Center title + subtitle
    font_title = load_font(FONT_SANS_BOLD_CANDIDATES, 76)
    font_sub = load_font(FONT_KO_CANDIDATES, 32)
    draw.text((76, 238), "mhkim's journal", font=font_title, fill=FG_LIGHT)
    draw.text(
        (76, 352),
        "Software Engineering · Java & Spring · JavaScript · DevOps · AI",
        font=font_sub,
        fill=FG_MUTED,
    )

    # Footer bar
    draw.line([(76, 488), (w - 76, 488)], fill=(55, 65, 81, 220), width=2)
    font_footer = load_font(FONT_KO_CANDIDATES, 25)
    font_pill = load_font(FONT_MONO_CANDIDATES, 22)
    draw.text((76, 520), "김명후 (hoo5886)  |  Tech & Research Notes", font=font_footer, fill=FG_SUB)

    pill_text = "Hugo + PaperMod"
    pb = draw.textbbox((0, 0), pill_text, font=font_pill)
    pw = pb[2] - pb[0] + 44
    ph = 46
    px = w - 76 - pw
    py = 514
    draw.rounded_rectangle(
        [px, py, px + pw, py + ph],
        radius=23,
        fill=(37, 99, 235, 38),
        outline=(96, 165, 250, 130),
        width=2,
    )
    draw.text((px + 22, py + 10), pill_text, font=font_pill, fill=(147, 197, 253, 255))

    return img.convert("RGB")


def main() -> int:
    STATIC_DIR.mkdir(parents=True, exist_ok=True)

    (STATIC_DIR / "favicon.svg").write_text(render_favicon_svg(), encoding="utf-8")

    icon_16 = render_monogram_icon(16)
    icon_32 = render_monogram_icon(32)
    icon_48 = render_monogram_icon(48)
    icon_180 = render_monogram_icon(180)

    icon_16.save(STATIC_DIR / "favicon-16x16.png")
    icon_32.save(STATIC_DIR / "favicon-32x32.png")
    icon_180.save(STATIC_DIR / "apple-touch-icon.png")
    icon_48.save(STATIC_DIR / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])

    og = render_og_image()
    og.save(STATIC_DIR / "og-image.png", optimize=True)

    generated = [
        "favicon.svg",
        "favicon.ico",
        "favicon-16x16.png",
        "favicon-32x32.png",
        "apple-touch-icon.png",
        "og-image.png",
    ]
    for name in generated:
        p = STATIC_DIR / name
        print(f"OK static/{name} ({p.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
