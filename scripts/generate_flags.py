#!/usr/bin/env python3
"""
Erzeugt wehende Flaggen-Modelle für Bedrock aus scripts/flags.json.

scripts/flags.json ist eine Kopie von src/main/resources/flags.json aus dem Plugin
(minecraft-cyberente). Nach Änderungen dort die Datei hierher kopieren und neu erzeugen.

Java-Spieler sehen die Flaggen als Block-Displays aus dem Plugin. Bedrock kennt keine
Display-Entities: Für Bedrock-Spieler steht an der Mastspitze ein unsichtbarer Marker-
Rüstungsständer mit dem Item ``cyberente:flag_<id>`` (Basis-Item ``minecraft:paper``) auf dem
Kopf. Geyser bildet es auf ein Bedrock-Item mit Attachable ab, das hier erzeugt wird.

Erzeugt bzw. aktualisiert:

- bedrock/models/entity/geometry.cyberente.flags.geo.json   eine Geometrie pro Flagge
- bedrock/animations/cyberente.flags.animation.json         Wehen (pro Flaggenbreite)
- bedrock/attachables/cyberente.flag_<id>.json              ein Attachable pro Flagge
- bedrock/textures/entity/flags/<id>.png                    Flaggenbild fürs Modell (Alpha = Leuchten)
- bedrock/textures/item/flags/<id>.png                      Flaggenbild fürs Inventar-Icon (deckend)
- bedrock/textures/item_texture.json                        Icon-Einträge cyberente.flag_*
- geysermc/geyser_mappings.json                             Einträge unter minecraft:paper

Aufruf aus dem Repo-Hauptordner: ``python3 scripts/generate_flags.py [pfad/zu/flags.json] && pnpm format``.
"""

import json
import re
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Größe, für die die Geometrie gebaut ist: Blöcke pro Flaggen-Pixel (FlagItem.Size.MITTEL im
# Plugin). Andere Größen skaliert das Plugin über das SCALE-Attribut des Rüstungsständers
# (Flaggen-Größe / REFERENCE_SCALE).
REFERENCE_SCALE = 0.2
PX = REFERENCE_SCALE * 16  # Bedrock-Pixel pro Flaggen-Pixel
MAST_OFFSET = 0.15 * 16  # Abstand des Tuchs zur Mastmitte (WaveAnimation.MAST_OFFSET)
THICKNESS = 0.8  # Dicke des Tuchs in Bedrock-Pixeln (0,05 Blöcke wie im Plugin)
OVERLAP = 1.04  # Spalten etwas breiter, damit beim Biegen keine Lücken entstehen

# Wind wie WaveAnimation.CALM im Plugin: Amplitude (rad), Geschwindigkeit (rad/s), Wellenlänge (Blöcke)
WIND_AMPLITUDE = 0.14
WIND_SPEED = 3.5
WIND_WAVELENGTH = 2.6

TEXTURE_SIZE = 64
TEXELS_PER_PIXEL = 4  # Streifen müssen nicht aufs Pixelraster passen (6 Streifen auf 9 Pixel)

# Farben der Bedrock-Texturen: die Farbstoff-Farben (DyeColor#getTextureDiffuseColor, wie bei
# Bannern) statt der Beton-Farben aus dem Plugin. Bedrock schattiert das Attachable deutlich
# dunkler als Java die Block-Displays, mit Beton-Farben wirkten die Flaggen fast schwarz.
BEDROCK_COLORS = {
    "white_concrete": (0xF9, 0xFF, 0xFE),
    "orange_concrete": (0xF9, 0x80, 0x1D),
    "magenta_concrete": (0xC7, 0x4E, 0xBD),
    "light_blue_concrete": (0x3A, 0xB3, 0xDA),
    "yellow_concrete": (0xFE, 0xD8, 0x3D),
    "lime_concrete": (0x80, 0xC7, 0x1F),
    "pink_concrete": (0xF3, 0x8B, 0xAA),
    "gray_concrete": (0x47, 0x4F, 0x52),
    "light_gray_concrete": (0x9D, 0x9D, 0x97),
    "cyan_concrete": (0x16, 0x9C, 0x9C),
    "purple_concrete": (0x89, 0x32, 0xB8),
    "blue_concrete": (0x3C, 0x44, 0xAA),
    "brown_concrete": (0x83, 0x54, 0x32),
    "green_concrete": (0x5E, 0x7C, 0x16),
    "red_concrete": (0xB0, 0x2E, 0x26),
    "black_concrete": (0x1D, 0x1D, 0x21),
}

# Leuchten des Tuchs: Das Material entity_emissive_alpha nimmt den Alphakanal als Maske – 255 =
# normal beleuchtet, 0 = leuchtet voll. Bedrock schattiert das Tuch (senkrechte Fläche am
# Rüstungsständer) so stark, dass die Flaggen auch mit hellen Farben dunkel wirkten; ein Teil
# Eigenleuchten gleicht das aus. Nachts leuchtet die Flagge dadurch leicht.
EMISSIVE_ALPHA = 150

ID_PATTERN = re.compile(r"[a-z0-9_]{1,32}")


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")


def write_png(path: Path, width: int, height: int, pixels) -> None:
    raw = b"".join(b"\x00" + bytes(c for px in row for c in px) for row in pixels)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def r(value: float) -> float:
    return round(value, 4)


def material(name: str) -> str:
    name = name.lower().removeprefix("minecraft:")
    if name not in BEDROCK_COLORS:
        raise ValueError(f"Unbekannte Farbe {name!r}, in BEDROCK_COLORS ergänzen")
    return name


def picture(design: dict):
    """Liefert (Breite, Höhe, farbe(x, y)) mit x, y in Flaggen-Pixeln (Kommazahlen erlaubt)."""
    if "rows" in design:
        palette = {key: material(value) for key, value in design["palette"].items()}
        rows = design["rows"]
        width, height = len(rows[0]), len(rows)
        return width, height, lambda x, y: palette[rows[int(y)][int(x)]]

    stripes = design["stripes"]
    colors = [material(c) for c in stripes["colors"]]
    width, height = design.get("width", 15), design.get("height", 9)
    if stripes["direction"] == "horizontal":
        # Wie FlagGrid.horizontalStripes: gleich hohe Streifen, auch zwischen den Pixeln
        return width, height, lambda x, y: colors[min(len(colors) - 1, int(y * len(colors) / height))]
    # Wie FlagGrid.verticalStripes: ganze Spalten
    return width, height, lambda x, y: colors[int(x) * len(colors) // width]


def texture(design: dict, alpha: int = 255):
    width, height, color = picture(design)
    texels = min(TEXELS_PER_PIXEL, TEXTURE_SIZE // width, TEXTURE_SIZE // height)
    if texels < 1:
        raise ValueError("Flagge zu groß für die Textur")
    pixels = [[(0, 0, 0, 0)] * TEXTURE_SIZE for _ in range(TEXTURE_SIZE)]
    for ty in range(height * texels):
        for tx in range(width * texels):
            rgb = BEDROCK_COLORS[color((tx + 0.5) / texels, (ty + 0.5) / texels)]
            pixels[ty][tx] = (*rgb, alpha)
    return width, height, texels, pixels


def geometry(flag_id: str, width: int, height: int, texels: int) -> dict:
    # Ursprung: Füße des Rüstungsständers = Mitte der Oberseite des Mastes. Das Tuch hängt von dort
    # nach unten und zeigt nach vorne (-Z, die Blickrichtung des Ständers = Flaggenrichtung).
    # Jede Spalte ist ein Knochen am vorigen, so biegt sich das Tuch wie eine Kette.
    bones = [
        {
            "name": "flag",
            "binding": "c.item_slot == 'head' ? 'head' : q.item_slot_to_bone_name(c.item_slot)",
            "pivot": [0, 0, 0],
        }
    ]
    for i in range(width):
        start = MAST_OFFSET + i * PX
        u = i * texels
        side = {"uv": [u, 0], "uv_size": [texels, height * texels]}
        edge = {"uv": [u, 0], "uv_size": [texels, 1]}
        bones.append(
            {
                "name": f"col{i}",
                "parent": "flag" if i == 0 else f"col{i - 1}",
                "pivot": [0, 0, r(-start)],
                "cubes": [
                    {
                        "origin": [r(-THICKNESS / 2), r(-height * PX), r(-(start + PX * OVERLAP))],
                        "size": [THICKNESS, r(height * PX), r(PX * OVERLAP)],
                        "uv": {
                            "east": side,
                            "west": side,
                            "north": side,
                            "south": side,
                            "up": edge,
                            "down": edge,
                        },
                    }
                ],
            }
        )
    length = MAST_OFFSET + width * PX
    return {
        "description": {
            "identifier": f"geometry.cyberente.flag_{flag_id}",
            "texture_width": TEXTURE_SIZE,
            "texture_height": TEXTURE_SIZE,
            "visible_bounds_width": r(2 * length / 16 + 1),
            "visible_bounds_height": r(height * PX / 16 + 1),
            "visible_bounds_offset": [0, r(-height * PX / 32), 0],
        },
        "bones": bones,
    }


def wave(width: int) -> dict:
    """Wie WaveAnimation.angles im Plugin, aber als Drehung jeder Spalte gegen die vorige."""
    import math

    column = REFERENCE_SCALE
    length = width * column
    k = 2 * math.pi / WIND_WAVELENGTH
    speed = math.degrees(WIND_SPEED)

    def angle(i: int) -> str:
        x = (i + 0.5) * column
        amplitude = math.degrees(WIND_AMPLITUDE) * (0.3 + 0.7 * x / length)
        phase = math.degrees(k * x)
        return f"{amplitude:.3f} * math.sin(q.life_time * {speed:.2f} - {phase:.2f} + v.flag_phase)"

    bones = {}
    for i in range(width):
        expression = angle(i) if i == 0 else f"{angle(i)} - {angle(i - 1)}"
        bones[f"col{i}"] = {"rotation": [0, expression, 0]}
    return {"loop": True, "bones": bones}


def attachable(flag_id: str, width: int) -> dict:
    return {
        "format_version": "1.10.0",
        "minecraft:attachable": {
            "description": {
                "identifier": f"cyberente:flag_{flag_id}",
                "materials": {"default": "entity_emissive_alpha", "enchanted": "entity_alphatest_glint"},
                "textures": {
                    "default": f"textures/entity/flags/{flag_id}",
                    "enchanted": "textures/misc/enchanted_item_glint",
                },
                "geometry": {"default": f"geometry.cyberente.flag_{flag_id}"},
                "scripts": {
                    "pre_animation": [
                        "v.head = c.item_slot == 'head' && !c.is_first_person;",
                        # Flaggen sollen nicht im Gleichtakt wehen: Phase aus der Position
                        "v.flag_phase = (q.position(0) * 37 + q.position(2) * 53);",
                    ],
                    "animate": [{"wave": "v.head"}, {"hide": "!v.head"}],
                },
                "animations": {
                    "wave": f"animation.cyberente.flag.wave_{width}",
                    "hide": "animation.cyberente.flag.hide",
                },
                "render_controllers": ["controller.render.item_default"],
            }
        },
    }


def main() -> None:
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "scripts/flags.json"
    designs = json.loads(source.read_text(encoding="utf-8"))

    for old in (ROOT / "bedrock/attachables").glob("cyberente.flag_*.json"):
        old.unlink()
    for folder in ("entity", "item"):
        for old in (ROOT / f"bedrock/textures/{folder}/flags").glob("*.png"):
            old.unlink()

    geometries = []
    widths = set()
    for flag_id, design in designs.items():
        if not ID_PATTERN.fullmatch(flag_id):
            raise ValueError(f"Ungültige Flaggen-ID {flag_id!r} (nur a-z, 0-9, _)")
        width, height, texels, pixels = texture(design)
        write_png(ROOT / f"bedrock/textures/item/flags/{flag_id}.png", TEXTURE_SIZE, TEXTURE_SIZE, pixels)
        _, _, _, glowing = texture(design, EMISSIVE_ALPHA)
        write_png(ROOT / f"bedrock/textures/entity/flags/{flag_id}.png", TEXTURE_SIZE, TEXTURE_SIZE, glowing)
        geometries.append(geometry(flag_id, width, height, texels))
        write_json(ROOT / f"bedrock/attachables/cyberente.flag_{flag_id}.json", attachable(flag_id, width))
        widths.add(width)

    write_json(
        ROOT / "bedrock/models/entity/geometry.cyberente.flags.geo.json",
        {"format_version": "1.16.0", "minecraft:geometry": geometries},
    )
    animations = {f"animation.cyberente.flag.wave_{w}": wave(w) for w in sorted(widths)}
    animations["animation.cyberente.flag.hide"] = {"loop": True, "bones": {"flag": {"scale": 0}}}
    write_json(
        ROOT / "bedrock/animations/cyberente.flags.animation.json",
        {"format_version": "1.8.0", "animations": animations},
    )

    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    textures = {k: v for k, v in data["texture_data"].items() if not k.startswith("cyberente.flag_")}
    for flag_id in designs:
        textures[f"cyberente.flag_{flag_id}"] = {"textures": f"textures/item/flags/{flag_id}"}
    data["texture_data"] = textures
    write_json(path, data)

    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    paper = [
        d for d in data["items"].get("minecraft:paper", []) if not d.get("model", "").startswith("cyberente:flag_")
    ]
    for flag_id in designs:
        paper.append(
            {
                "bedrock_identifier": f"cyberente:flag_{flag_id}",
                "model": f"cyberente:flag_{flag_id}",
                "type": "definition",
                "bedrock_options": {"allow_offhand": False},
            }
        )
    data["items"]["minecraft:paper"] = paper
    write_json(path, data)

    print(f"{len(designs)} Flaggen erzeugt.")


if __name__ == "__main__":
    main()
