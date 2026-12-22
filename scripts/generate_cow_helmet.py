#!/usr/bin/env python3
"""
Erzeugt den Glashelm der Mondkühe (``cyberente:cow_helmet``, Basis-Item ``minecraft:paper``).

Java-Spieler sehen den Helm im Plugin als Glasblock (Item-Display). Bedrock kennt keine
Display-Entities, deshalb reitet ein unsichtbarer Rüstungsständer (Marker) auf der Kuh und trägt
das Item auf dem Kopf. Geyser bildet es auf ein Bedrock-Item mit Attachable (3D-Modell) ab.

Erzeugt bzw. aktualisiert:

- java/assets/cyberente/items/cow_helmet.json                    Item-Definition
- java/assets/cyberente/models/item/cow_helmet.json              Glaswürfel
- bedrock/models/entity/geometry.cyberente.cow_helmet.geo.json   Geometrie (Glas und Rahmen)
- bedrock/animations/cyberente.cow_helmet.animation.json         in der Hand ausblenden
- bedrock/attachables/cyberente.cow_helmet.json                  Attachable
- bedrock/render_controllers/cyberente.cow_helmet.render_controllers.json
                                                                 Glas halbtransparent, Rahmen deckend
- bedrock/textures/entity/cow_helmet.png                         Textur (Glas, Rahmen)
- bedrock/textures/item/cow_helmet.png                           Inventar-Icon
- bedrock/textures/item_texture.json                             Icon-Eintrag cyberente.cow_helmet
- geysermc/geyser_mappings.json                                  Eintrag unter minecraft:paper

Aufruf aus dem Repo-Hauptordner: ``python3 scripts/generate_cow_helmet.py && pnpm format``.
Keine Abhängigkeiten außer der Standardbibliothek.
"""

import json
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

NAME = "cow_helmet"
IDENTIFIER = f"cyberente:{NAME}"

PIXELS = 16  # Pixel pro Block

# Kantenlänge des Helms und seine Mitte an einer ausgewachsenen Kuh, in Blöcken.
HELMET_SIZE = 0.8
HELMET_HEIGHT = 1.25  # über dem Boden
HELMET_FORWARD = 0.69  # vor der Mitte der Kuh
FRAME_WIDTH = 0.05

# Geyser setzt den Rüstungsständer (Marker, kein eigener Versatz) auf Hitbox-Höhe der Kuh × 0,75
# = 1,4 × 0,75 = 1,05 Blöcke über den Boden, wie beim Auto (siehe BEDROCK_Y_OFFSET in
# generate_car.py). Die Geometrie wird um so viel nach unten verschoben. Sitzt der Helm auf Bedrock
# zu hoch oder zu tief, nur diesen Wert anpassen und neu erzeugen.
BEDROCK_Y_OFFSET = -1.05 * PIXELS  # Pixel

# Textur 32×16: links das Glas, rechts der Rahmen
TILE = 16
GLASS_UV = (0, 0)
FRAME_UV = (16, 0)
GLASS_COLOR = (0xC4, 0xE4, 0xF2)
FRAME_COLOR = (0xE6, 0xEA, 0xEC)
GLASS_ALPHA = 60
SHINE_ALPHA = 130

SIDES = ("north", "east", "south", "west", "up", "down")


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")


def write_png(path: Path, pixels) -> None:
    """pixels: Liste von Zeilen, jede Zeile Liste von (r, g, b, a)."""
    raw = b"".join(b"\x00" + bytes(c for px in row for c in px) for row in pixels)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", len(pixels[0]), len(pixels), 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def r(value: float) -> float:
    return round(value, 4)


# ---------------------------------------------------------------- Java


def java_model() -> None:
    faces = {side: {"uv": [0, 0, 16, 16], "texture": "#glass"} for side in SIDES}
    write_json(
        ROOT / f"java/assets/cyberente/models/item/{NAME}.json",
        {
            "parent": "minecraft:block/block",
            "textures": {"glass": "minecraft:block/glass", "particle": "#glass"},
            "elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": faces}],
        },
    )
    write_json(
        ROOT / f"java/assets/cyberente/items/{NAME}.json",
        {"model": {"type": "minecraft:model", "model": f"cyberente:item/{NAME}"}},
    )


# ---------------------------------------------------------------- Bedrock


def cube(center, size, uv) -> dict:
    return {
        "origin": [r(c - s / 2) for c, s in zip(center, size)],
        "size": [r(s) for s in size],
        "uv": {side: {"uv": list(uv), "uv_size": [TILE, TILE]} for side in SIDES},
    }


def bedrock_geometry() -> None:
    # Bedrock-Modelle schauen nach -Z
    center = (0, HELMET_HEIGHT * PIXELS + BEDROCK_Y_OFFSET, -HELMET_FORWARD * PIXELS)
    size = HELMET_SIZE * PIXELS
    width = FRAME_WIDTH * PIXELS
    edge = (size - width) / 2

    glass = [cube(center, (size - width,) * 3, GLASS_UV)]
    # Zwölf Kanten: je Achse vier Stäbe. Nur die X-Stäbe laufen durch die Ecken, sonst flackern sie.
    frame = []
    for axis in range(3):
        others = [other for other in range(3) if other != axis]
        for a in (-edge, edge):
            for b in (-edge, edge):
                position = list(center)
                position[others[0]] += a
                position[others[1]] += b
                bar = [width] * 3
                bar[axis] = size if axis == 0 else size - 2 * width
                frame.append(cube(position, bar, FRAME_UV))

    write_json(
        ROOT / f"bedrock/models/entity/geometry.cyberente.{NAME}.geo.json",
        {
            "format_version": "1.16.0",
            "minecraft:geometry": [
                {
                    "description": {
                        "identifier": f"geometry.cyberente.{NAME}",
                        "texture_width": 2 * TILE,
                        "texture_height": TILE,
                        "visible_bounds_width": 3,
                        "visible_bounds_height": 3,
                        "visible_bounds_offset": [0, 0.5, 0],
                    },
                    "bones": [
                        {
                            "name": "helmet",
                            "binding": "c.item_slot == 'head' ? 'head' : q.item_slot_to_bone_name(c.item_slot)",
                            "pivot": [0, 0, 0],
                        },
                        {"name": "helmet_frame", "parent": "helmet", "pivot": [0, 0, 0], "cubes": frame},
                        # Eigener Knochen: bekommt im Render-Controller das halbtransparente Material
                        {"name": "helmet_glass", "parent": "helmet", "pivot": [0, 0, 0], "cubes": glass},
                    ],
                }
            ],
        },
    )


def bedrock_attachable() -> None:
    write_json(
        ROOT / f"bedrock/animations/cyberente.{NAME}.animation.json",
        {
            "format_version": "1.8.0",
            "animations": {
                # In der Hand oder in der Ego-Perspektive: nicht zeigen (sitzt versetzt)
                f"animation.cyberente.{NAME}.hide": {"loop": True, "bones": {"helmet": {"scale": 0}}},
            },
        },
    )
    write_json(
        ROOT / f"bedrock/render_controllers/cyberente.{NAME}.render_controllers.json",
        {
            "format_version": "1.10.0",
            "render_controllers": {
                f"controller.render.cyberente.{NAME}": {
                    "geometry": "Geometry.default",
                    "materials": [{"*": "Material.default"}, {"helmet_glass": "Material.glass"}],
                    "textures": ["Texture.default"],
                }
            },
        },
    )
    write_json(
        ROOT / f"bedrock/attachables/cyberente.{NAME}.json",
        {
            "format_version": "1.10.0",
            "minecraft:attachable": {
                "description": {
                    "identifier": IDENTIFIER,
                    "materials": {
                        "default": "entity_alphatest_one_sided",
                        "glass": "entity_alphablend",
                        "enchanted": "entity_alphatest_glint",
                    },
                    "textures": {
                        "default": f"textures/entity/{NAME}",
                        "enchanted": "textures/misc/enchanted_item_glint",
                    },
                    "geometry": {"default": f"geometry.cyberente.{NAME}"},
                    "scripts": {
                        "pre_animation": ["v.head = c.item_slot == 'head' && !c.is_first_person;"],
                        "animate": [{"hide": "!v.head"}],
                    },
                    "animations": {"hide": f"animation.cyberente.{NAME}.hide"},
                    "render_controllers": [f"controller.render.cyberente.{NAME}"],
                }
            },
        },
    )


def glass_pixel(x: int, y: int) -> tuple:
    """Fast klares Glas mit zwei hellen Spiegelungen."""
    shine = x - y in (3, 4) or x - y == -6
    return (*GLASS_COLOR, SHINE_ALPHA if shine else GLASS_ALPHA)


def bedrock_textures() -> None:
    frame = (*FRAME_COLOR, 255)
    texture = [[glass_pixel(x, y) for x in range(TILE)] + [frame] * TILE for y in range(TILE)]
    write_png(ROOT / f"bedrock/textures/entity/{NAME}.png", texture)

    # Icon: Glaswürfel von vorne mit hellem Rahmen und durchsichtigem Rand
    clear = (0, 0, 0, 0)
    icon = []
    for y in range(TILE):
        row = []
        for x in range(TILE):
            border = min(x, y, TILE - 1 - x, TILE - 1 - y)
            row.append(clear if border < 1 else frame if border == 1 else glass_pixel(x, y))
        icon.append(row)
    write_png(ROOT / f"bedrock/textures/item/{NAME}.png", icon)


def item_texture_json() -> None:
    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["texture_data"][f"cyberente.{NAME}"] = {"textures": f"textures/item/{NAME}"}
    write_json(path, data)


def geyser_mappings() -> None:
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    paper = [d for d in data["items"].get("minecraft:paper", []) if d.get("model") != IDENTIFIER]
    paper.append(
        {
            "bedrock_identifier": IDENTIFIER,
            "model": IDENTIFIER,
            "type": "definition",
            "bedrock_options": {"allow_offhand": False},
        }
    )
    data["items"]["minecraft:paper"] = paper
    write_json(path, data)


if __name__ == "__main__":
    java_model()
    bedrock_geometry()
    bedrock_attachable()
    bedrock_textures()
    item_texture_json()
    geyser_mappings()
    print("Kuhhelm erzeugt.")
