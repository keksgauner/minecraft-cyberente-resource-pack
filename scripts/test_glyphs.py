#!/usr/bin/env python3
"""
Prüft die Glyphen (eigene Schriftzeichen) für Java und Bedrock.

Java: java/assets/minecraft/font/default.json – jeder ``bitmap``-Provider muss auf ein
vorhandenes Bild zeigen, das Bild muss sich sauber in die Zeichen-Zellen teilen lassen und
kein Zeichen darf doppelt vergeben sein.

Bedrock: bedrock/font/glyph_E2.png (erzeugt von scripts/generate_glyph_e2.py) – für jedes
Zeichen \\uE200–\\uE2FF aus der Java-Font muss die passende Zelle etwas enthalten, alle anderen
Zellen müssen leer sein. Schlägt das fehl, wurde vergessen, ``pnpm run generate:glyphs``
auszuführen.

Aufruf aus dem Repo-Hauptordner: ``pnpm run test:glyphs`` (oder ``python3 -I scripts/test_glyphs.py``).
Keine Abhängigkeiten außer der Standardbibliothek.
"""

import json
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONT_JSON = ROOT / "java/assets/minecraft/font/default.json"
JAVA_ASSETS = ROOT / "java/assets"
GLYPH_PAGE = ROOT / "bedrock/font/glyph_E2.png"

GRID = 16  # 16 x 16 Zellen pro Glyph-Seite
CELL = 160  # muss zu CELL in generate_glyph_e2.py passen
PAGE_START = 0xE200
PAGE_END = 0xE2FF

errors: list[str] = []
warnings: list[str] = []


def error(message: str) -> None:
    errors.append(message)


def warn(message: str) -> None:
    warnings.append(message)


# --- PNG lesen (nur Standardbibliothek) -------------------------------------------------------


def png_chunks(path: Path):
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("keine PNG-Datei")
    pos = 8
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        kind = data[pos + 4 : pos + 8]
        yield kind, data[pos + 8 : pos + 8 + length]
        pos += 12 + length


def png_header(path: Path) -> tuple[int, int, int, int, int]:
    """Breite, Höhe, Bit-Tiefe, Farbtyp, Interlace."""
    for kind, body in png_chunks(path):
        if kind == b"IHDR":
            width, height, depth, color, _, _, interlace = struct.unpack(">IIBBBBB", body)
            return width, height, depth, color, interlace
    raise ValueError("IHDR fehlt")


def png_alpha_rows(path: Path):
    """Liefert pro Bildzeile die Alpha-Werte (nur 8-Bit-RGBA ohne Interlace)."""
    width, height, depth, color, interlace = png_header(path)
    if depth != 8 or color != 6 or interlace != 0:
        raise ValueError(f"erwartet 8-Bit-RGBA ohne Interlace (Bit-Tiefe {depth}, Farbtyp {color})")
    raw = zlib.decompress(b"".join(body for kind, body in png_chunks(path) if kind == b"IDAT"))
    bpp, stride = 4, width * 4
    prev = bytearray(stride)
    prev_zero = True
    pos = 0
    for _ in range(height):
        filter_type = raw[pos]
        line = bytearray(raw[pos + 1 : pos + 1 + stride])
        pos += 1 + stride
        if prev_zero and line.count(0) == stride:
            # Leere Zeile unter leerer Zeile bleibt bei jedem Filter leer (schneller Weg).
            yield line[3::4]
            continue
        if filter_type == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif filter_type == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif filter_type == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif filter_type == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[i] = (line[i] + pred) & 0xFF
        elif filter_type != 0:
            raise ValueError(f"unbekannter PNG-Filter {filter_type}")
        prev = line
        prev_zero = line.count(0) == stride
        yield line[3::4]


# --- Java-Font prüfen ------------------------------------------------------------------------


def resolve_texture(file_ref: str) -> Path:
    namespace, rel = file_ref.split(":", 1) if ":" in file_ref else ("minecraft", file_ref)
    return JAVA_ASSETS / namespace / "textures" / rel


def check_java_font() -> set[int]:
    """Prüft default.json und liefert alle vergebenen Zeichen \\uE200–\\uE2FF."""
    text = FONT_JSON.read_text(encoding="utf-8")
    for ch in sorted({c for c in text if ord(c) > 0x7E}):
        error(f"default.json enthält das Zeichen \\u{ord(ch):04X} direkt – als \\u{ord(ch):04X} schreiben, damit der Code sichtbar bleibt")
    font = json.loads(text)
    seen: dict[int, str] = {}
    for index, provider in enumerate(font.get("providers", [])):
        if provider.get("type") != "bitmap":
            continue
        where = f"Provider {index} ({provider.get('file', '?')})"
        chars = provider.get("chars")
        if not isinstance(chars, list) or not chars or not all(isinstance(r, str) and r for r in chars):
            error(f"{where}: 'chars' muss eine nicht leere Liste von Zeichenketten sein")
            continue
        if len({len(row) for row in chars}) != 1:
            error(f"{where}: alle Zeilen in 'chars' müssen gleich lang sein")
        if "ascent" not in provider:
            error(f"{where}: 'ascent' fehlt")
        elif provider["ascent"] > provider.get("height", 8):
            error(f"{where}: 'ascent' ({provider['ascent']}) ist größer als 'height' ({provider.get('height', 8)})")

        texture = resolve_texture(provider.get("file", ""))
        if not texture.is_file():
            error(f"{where}: Bild nicht gefunden: {texture.relative_to(ROOT)}")
        else:
            try:
                width, height, *_ = png_header(texture)
            except ValueError as exc:
                error(f"{where}: {exc}")
            else:
                cols, rows = max(len(row) for row in chars), len(chars)
                if width % cols or height % rows:
                    error(f"{where}: Bild {width}x{height} lässt sich nicht in {cols}x{rows} Zellen teilen")

        for row in chars:
            for ch in row:
                code = ord(ch)
                if code == 0:  # Platzhalter für leere Zellen
                    continue
                if code in seen:
                    error(f"\\u{code:04X} ist doppelt vergeben: {seen[code]} und {provider.get('file')}")
                seen[code] = provider.get("file", "?")
                if not 0xE000 <= code <= 0xF8FF:
                    warn(f"\\u{code:04X} liegt nicht im Private-Use-Bereich und überschreibt ein normales Zeichen")
                elif not PAGE_START <= code <= PAGE_END:
                    warn(f"\\u{code:04X} liegt außerhalb von \\uE200–\\uE2FF – Bedrock-Spieler sehen es nicht")
    return {code for code in seen if PAGE_START <= code <= PAGE_END}


# --- Bedrock-Glyph-Seite prüfen --------------------------------------------------------------


def check_bedrock_page(expected: set[int]) -> None:
    if not GLYPH_PAGE.is_file():
        if expected:
            error(f"{GLYPH_PAGE.relative_to(ROOT)} fehlt – 'pnpm run generate:glyphs' ausführen")
        return
    try:
        width, height, *_ = png_header(GLYPH_PAGE)
        if (width, height) != (GRID * CELL, GRID * CELL):
            error(f"{GLYPH_PAGE.relative_to(ROOT)} ist {width}x{height}, erwartet {GRID * CELL}x{GRID * CELL}")
            return
        filled = [[False] * GRID for _ in range(GRID)]
        for y, alpha in enumerate(png_alpha_rows(GLYPH_PAGE)):
            row = filled[y // CELL]
            for col in range(GRID):
                if not row[col] and alpha[col * CELL : (col + 1) * CELL].count(0) != CELL:
                    row[col] = True
    except ValueError as exc:
        error(f"{GLYPH_PAGE.relative_to(ROOT)}: {exc}")
        return

    for xx in range(GRID * GRID):
        code = PAGE_START + xx
        has_pixels = filled[xx >> 4][xx & 0x0F]
        if code in expected and not has_pixels:
            error(f"\\u{code:04X}: Zelle in glyph_E2.png ist leer – 'pnpm run generate:glyphs' ausführen")
        elif code not in expected and has_pixels:
            error(f"\\u{code:04X}: Zelle in glyph_E2.png ist belegt, das Zeichen fehlt aber in default.json – neu erzeugen")


def main() -> int:
    if not FONT_JSON.is_file():
        if GLYPH_PAGE.is_file():
            error(f"{GLYPH_PAGE.relative_to(ROOT)} existiert, aber {FONT_JSON.relative_to(ROOT)} fehlt")
        else:
            print("Keine Glyphen definiert – nichts zu prüfen.")
    else:
        expected = check_java_font()
        check_bedrock_page(expected)
        print(f"{len(expected)} Glyphen im Bereich \\uE200–\\uE2FF geprüft.")

    for message in warnings:
        print(f"[WARNUNG] {message}")
    for message in errors:
        print(f"[FEHLER] {message}", file=sys.stderr)
    if errors:
        return 1
    print("Glyphen OK.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
