#!/usr/bin/env python3
"""
Genereer terminal-stijl PNG screenshots van de CLI voor de README.

Rendert elke screenshot met een macOS-achtig venster-frame en
syntax-highlighting (ANSI-kleuren) op een donker terminal-thema.

Gebruik:
    python scripts/make_screenshots.py

Output:
    docs/screenshots/*.png
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import Iterable, List, Tuple

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT_DIR = ROOT / "docs" / "screenshots"
OUT_DIR.mkdir(parents=True, exist_ok=True)


BG = (24, 24, 27)
HEADER_BG = (39, 39, 42)
FG = (228, 228, 231)
DIM = (161, 161, 170)
ACCENT = (56, 189, 248)
GREEN = (34, 197, 94)
YELLOW = (250, 204, 21)
RED = (239, 68, 68)
MAGENTA = (192, 132, 252)
CYAN = (103, 232, 249)
ORANGE = (251, 146, 60)

PADDING_X = 22
PADDING_Y = 18
HEADER_H = 32
LINE_H = 20
FONT_SIZE = 15
CORNER_RADIUS = 10


def load_font(size: int) -> ImageFont.FreeTypeFont:
    """Probeer een mooie monospace font te vinden, fallback op default."""
    candidates = [
        r"C:\Windows\Fonts\CascadiaMono.ttf",
        r"C:\Windows\Fonts\CascadiaCode.ttf",
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\lucon.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default()


def colorize(line: str) -> List[Tuple[str, Tuple[int, int, int]]]:
    """Eenvoudige regex-gebaseerde syntax highlighting per regel."""
    segs: List[Tuple[str, Tuple[int, int, int]]] = []
    low = line.lower()

    if line.startswith("$ "):
        return [("$ ", GREEN), (line[2:], FG)]
    if line.startswith("[AUTH]") or line.startswith("[OK]"):
        return [(line, GREEN)]
    if line.startswith("[INFO]"):
        return [(line, ACCENT)]
    if line.startswith("[WAARSCHUWING]") or line.startswith("[WARN]"):
        return [(line, YELLOW)]
    if line.startswith("[ERROR]") or line.startswith("[FATAL]") or line.startswith("[FOUT]"):
        return [(line, RED)]
    if set(line.strip()) <= {"=", " "} and line.strip():
        return [(line, ACCENT)]
    if set(line.strip()) <= {"-", " "} and line.strip():
        return [(line, DIM)]
    if line.startswith("+") and line.endswith("+") and set(line.strip("+ ")) <= {"-"}:
        return [(line, MAGENTA)]
    if line.startswith("|") and line.endswith("|"):
        return [(line, MAGENTA)]
    if "DIGIPASSEN" in line or "MEDIA (" in line:
        return [(line, CYAN)]

    m = re.match(r"^(\s*\d+)\s+(photo|video)\s+(JA|NEE|JA |NO )\s+(\S+)\s+(.+?)\s+([0-9a-f\-]{8,})\s*$", line)
    if m:
        idx, mtype, dl, date, poi, fid = m.groups()
        dl_color = GREEN if dl.strip() == "JA" else DIM
        type_color = MAGENTA if mtype == "video" else ORANGE
        segs.append((f"{idx} ", DIM))
        segs.append((f"{mtype:<5} ", type_color))
        segs.append((f"{dl:<3} ", dl_color))
        segs.append((f"{date:<12} ", ACCENT))
        segs.append((f"{poi:<30} ", FG))
        segs.append((fid, DIM))
        return segs

    m = re.match(r"^(\s*\[\s*\d+/\d+\])\s+(OK|ERR|FOUT)\s+(.*)$", line)
    if m:
        idx, status, rest = m.groups()
        status_color = GREEN if status == "OK" else RED
        return [(idx + " ", DIM), (status + " ", status_color), (rest, FG)]

    if "NEE" in line and " photo " in low or " video " in low:
        return [(line, FG)]

    if low.startswith("totaal") or "origineel beschikbaar" in low or "totaal:" in low:
        return [(line, YELLOW)]

    if re.match(r"^\s*\d+\)\s", line):
        return [(line, ACCENT)]
    if line.lower().startswith("keuze:") or line.lower().startswith("doelmap"):
        return [(line, CYAN)]

    return [(line, FG)]


def render(lines: Iterable[str], out_path: Path, title: str = "Efteling Photos CLI") -> None:
    """Render terminal output naar PNG met macOS-style window frame."""
    lines = list(lines)
    font = load_font(FONT_SIZE)
    title_font = load_font(13)

    char_w = font.getlength("M")
    max_chars = max((len(line) for line in lines), default=40)
    max_chars = max(max_chars, 72)
    width = int(char_w * max_chars) + PADDING_X * 2
    height = PADDING_Y * 2 + HEADER_H + LINE_H * len(lines)
    width = max(width, 760)

    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)

    draw.rectangle((0, 0, width, HEADER_H), fill=HEADER_BG)
    for i, color in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        cx = 18 + i * 20
        cy = HEADER_H // 2
        draw.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=color)
    try:
        tw = title_font.getlength(title)
    except AttributeError:
        tw = len(title) * 7
    draw.text(((width - tw) / 2, 8), title, fill=DIM, font=title_font)

    y = HEADER_H + PADDING_Y
    for line in lines:
        x = PADDING_X
        for text, color in colorize(line):
            draw.text((x, y), text, fill=color, font=font)
            try:
                x += font.getlength(text)
            except AttributeError:
                x += len(text) * char_w
        y += LINE_H

    img.save(out_path, "PNG", optimize=True)
    print(f"[OK] {out_path} ({img.size[0]}x{img.size[1]})")


LIST_OUTPUT = """\
$ python efteling_cli.py list
+------------------------------------------------------------------------------+
|                        EFTELING DIGIPASS - OVERZICHT                         |
+------------------------------------------------------------------------------+
[AUTH] Inloggen als jouw@email.nl (region=eu-west-1)
[AUTH] OK (token geldig voor 120 min)

================================================================================
DIGIPASSEN (1)
================================================================================
  69c0ead02643b00fb2b1b759  [INACTIEF]  bijgewerkt: 2026-04-20T15:27:19+02:00

================================================================================
MEDIA (8 items)
================================================================================
#   Type  DL  Datum        Attractie                      fileId
--------------------------------------------------------------------------------
1   photo NEE 2026-04-19   Symbolica                      39a99a11-3c07-11f1-80d4
2   photo NEE 2026-04-19   Vogel Rok                      513a4451-3bf7-11f1-b04e
3   photo NEE 2026-04-19   De Vliegende Hollander         caefd801-3bed-11f1-a11b
4   video NEE 2026-04-19   De Vliegende Hollander (video) dc888b20-3bed-11f1-be55
5   photo NEE 2026-04-19   De Vliegende Hollander         c6c58f41-3bed-11f1-a11b
6   video NEE 2026-04-19   De Vliegende Hollander (video) d87f37e0-3bed-11f1-be55
7   photo NEE 2026-04-19   Pirana                         2a8bd2d1-3bd7-11f1-9697
8   video NEE 2026-04-19   Pirana (video)                 2b81cb90-3bd7-11f1-9b1f

  Totaal: 5 foto's, 3 video's
  Originele kwaliteit beschikbaar: 0/8
  (Geen actieve Digital Photo Pass -> alleen thumbnails downloadbaar)
"""

DOWNLOAD_OUTPUT = """\
$ python efteling_cli.py download --dir ./mijn_fotos
+------------------------------------------------------------------------------+
|                        DOWNLOAD NAAR: ./mijn_fotos                           |
+------------------------------------------------------------------------------+
[AUTH] Inloggen als jouw@email.nl (region=eu-west-1)
[AUTH] OK (token geldig voor 120 min)

8 items te downloaden...

  [ 1/ 8] OK    Symbolica                      -> 2026-04-19_Symbolica_39a99a11.jpg (13.420 bytes)
  [ 2/ 8] OK    Vogel Rok                      -> 2026-04-19_Vogel Rok_513a4451.jpg (11.875 bytes)
  [ 3/ 8] OK    De Vliegende Hollander         -> 2026-04-19_De Vliegende_caefd801.jpg (12.304 bytes)
  [ 4/ 8] OK    De Vliegende Hollander (video) -> 2026-04-19_De Vliegende_dc888b20_video_thumb.jpg (14.098 bytes)
  [ 5/ 8] OK    De Vliegende Hollander         -> 2026-04-19_De Vliegende_c6c58f41.jpg (12.716 bytes)
  [ 6/ 8] OK    De Vliegende Hollander (video) -> 2026-04-19_De Vliegende_d87f37e0_video_thumb.jpg (13.911 bytes)
  [ 7/ 8] OK    Pirana                         -> 2026-04-19_Pirana_2a8bd2d1.jpg (13.002 bytes)
  [ 8/ 8] OK    Pirana (video)                 -> 2026-04-19_Pirana_2b81cb90_video_thumb.jpg (14.220 bytes)

[OK] 8/8 bestanden gedownload (105.546 bytes totaal)
     Locatie: C:\\Users\\you\\Downloads\\mijn_fotos

[WAARSCHUWING] Dit zijn thumbnails (lage resolutie).
                Originele kwaliteit vereist een Digital Photo Pass.
"""

INTERACTIVE_OUTPUT = """\
$ python efteling_cli.py
+------------------------------------------------------------------------------+
|                        EFTELING PHOTOS - INTERACTIEF                         |
+------------------------------------------------------------------------------+
[AUTH] Inloggen als jouw@email.nl (region=eu-west-1)
[AUTH] OK (token geldig voor 120 min)

--------------------------------------------------------------------------------
 DigiPasses: 1 | Media: 8 items (5 foto's, 3 video's)
--------------------------------------------------------------------------------
 1) Toon DigiPass overzicht
 2) Toon alle media
 3) Download alle thumbnails
 4) Download media per attractie
 5) Toon info over 1 media item
 6) Export metadata naar JSON
 7) Vernieuwen (refresh)
 0) Stoppen

Keuze: 3
Doelmap [downloads]: ./mijn_fotos
  [ 1/ 8] OK  Symbolica                      -> 2026-04-19_Symbolica_39a99a11.jpg
  [ 2/ 8] OK  Vogel Rok                      -> 2026-04-19_Vogel Rok_513a4451.jpg
  [ 3/ 8] OK  De Vliegende Hollander         -> 2026-04-19_De Vliegende_caefd801.jpg
"""


def main() -> int:
    render(LIST_OUTPUT.splitlines(), OUT_DIR / "cli-list.png",
           title="efteling_cli.py list")
    render(DOWNLOAD_OUTPUT.splitlines(), OUT_DIR / "cli-download.png",
           title="efteling_cli.py download")
    render(INTERACTIVE_OUTPUT.splitlines(), OUT_DIR / "cli-interactive.png",
           title="efteling_cli.py (interactief)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
