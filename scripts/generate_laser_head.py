#!/usr/bin/env python3
"""
Erzeugt den Kopf des Abwehr-Lasers gegen Meteoroiden (``cyberente:laser_head``, Basis-Item
``minecraft:paper``).

Der Kopf schwebt und dreht sich über einem Block, wie das Buch über dem Zaubertisch. Java-Spieler
sehen ihn im Plugin als Item-Display (Transform ``FIXED``, Skalierung 1). Bedrock kennt keine
Display-Entities, deshalb steht ein unsichtbarer Rüstungsständer (Marker) mit den Füßen in der Mitte
des Kopfes und trägt das Item auf dem Kopf. Geyser bildet es auf ein Bedrock-Item mit Attachable
(3D-Modell) ab.

Im Modell zeigt der Lauf nach oben (+Y), das Plugin dreht ihn. Ursprung ist die Mitte des Kopfes.

Erzeugt bzw. aktualisiert:

- java/assets/cyberente/items/laser_head.json                    Item-Definition
- java/assets/cyberente/models/item/laser_head.json              Modell, um (8, 8, 8) zentriert
- java/assets/cyberente/textures/item/laser_head.png             Textur (Sockel, Lauf, Linse, Rippen)
- bedrock/models/entity/geometry.cyberente.laser_head.geo.json   Geometrie
- bedrock/animations/cyberente.laser_head.animation.json         in der Hand ausblenden
- bedrock/attachables/cyberente.laser_head.json                  Attachable
- bedrock/render_controllers/cyberente.laser_head.render_controllers.json
                                                                 ein deckendes Material
- bedrock/textures/entity/laser_head.png                         Textur (wie Java)
- bedrock/textures/item/laser_head.png                           Inventar-Icon
- bedrock/textures/item_texture.json                             Icon-Eintrag cyberente.laser_head
- geysermc/geyser_mappings.json                                  Eintrag unter minecraft:paper

Aufruf aus dem Repo-Hauptordner: ``python3 scripts/generate_laser_head.py && pnpm format``.
Keine Abhängigkeiten außer der Standardbibliothek.
"""

import json
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

NAME = "laser_head"
IDENTIFIER = f"cyberente:{NAME}"

PIXELS = 16  # Pixel pro Block

# Quader des Kopfes: Rolle, Mitte x/y/z, Größe x/y/z, in Blöcken um die Mitte des Kopfes.
# Der Kopf ist um 180° um die Hochachse symmetrisch, vorne und hinten sehen gleich aus.
PARTS = [
    ("body", (0, -0.2, 0), (0.5, 0.3, 0.5)),  # Sockel
    ("barrel", (0, 0.15, 0), (0.22, 0.6, 0.22)),  # Lauf
    ("lens", (0, 0.5, 0), (0.12, 0.12, 0.12)),  # leuchtende Spitze
    ("fin", (0.3, -0.2, 0), (0.1, 0.2, 0.3)),  # Kühlrippen links und rechts
    ("fin", (-0.3, -0.2, 0), (0.1, 0.2, 0.3)),
]

# Bedrock: Ursprung der Geometrie sind die Füße des Rüstungsständers (Marker), und die stehen in der
# Mitte des Kopfes. Geyser gibt einem Marker ohne Reittier keinen eigenen Versatz, deshalb 0. Im
# Spiel noch nicht geprüft: Sitzt der Kopf auf Bedrock zu hoch oder zu tief, nur diesen Wert
# anpassen und neu erzeugen.
BEDROCK_Y_OFFSET = 0.0  # Pixel

# Textur 32×32, eine Kachel je Rolle
TILE = 16
TILES = {"body": (0, 0), "barrel": (16, 0), "lens": (0, 16), "fin": (16, 16)}
COLORS = {
    "body": (0x2E, 0x32, 0x3A),  # dunkles Metall
    "barrel": (0x8A, 0x90, 0x98),  # grau
    "lens": (0xFF, 0x2A, 0x1E),  # rot
    "fin": (0x1E, 0x21, 0x27),
}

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
    elements = []
    for role, center, size in PARTS:
        # Die Mitte des Kopfes liegt auf der Modellmitte (8, 8, 8): Um sie dreht das Item-Display.
        u, v = (c / 2 for c in TILES[role])  # Java rechnet UV immer in 16teln der Textur
        element = {
            "from": [r(8 + (c - s / 2) * PIXELS) for c, s in zip(center, size)],
            "to": [r(8 + (c + s / 2) * PIXELS) for c, s in zip(center, size)],
            "faces": {side: {"uv": [u, v, u + 8, v + 8], "texture": "#laser"} for side in SIDES},
        }
        if role == "lens":
            element["shade"] = False  # die Linse bleibt auf allen Seiten gleich hell
        elements.append(element)

    write_json(
        ROOT / f"java/assets/cyberente/models/item/{NAME}.json",
        {
            # Ohne Eltern-Modell: Alle Ansichten ohne Eintrag bleiben ungedreht und unskaliert.
            "textures": {"laser": f"cyberente:item/{NAME}", "particle": "#laser"},
            "elements": elements,
            "display": {
                "gui": {"rotation": [30, 225, 0], "scale": [0.9, 0.9, 0.9]},
                "ground": {"translation": [0, 2, 0], "scale": [0.5, 0.5, 0.5]},
                # Item-Display im Plugin: 16 Modell-Einheiten = 1 Block, nichts gedreht
                "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
                "thirdperson_righthand": {"scale": [0.5, 0.5, 0.5]},
                "thirdperson_lefthand": {"scale": [0.5, 0.5, 0.5]},
                "firstperson_righthand": {"rotation": [0, 45, 0], "scale": [0.5, 0.5, 0.5]},
                "firstperson_lefthand": {"rotation": [0, 225, 0], "scale": [0.5, 0.5, 0.5]},
            },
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
    cubes = []
    for role, (x, y, z), size in PARTS:
        center = (x * PIXELS, y * PIXELS + BEDROCK_Y_OFFSET, z * PIXELS)
        cubes.append(cube(center, [s * PIXELS for s in size], TILES[role]))

    write_json(
        ROOT / f"bedrock/models/entity/geometry.cyberente.{NAME}.geo.json",
        {
            "format_version": "1.16.0",
            "minecraft:geometry": [
                {
                    "description": {
                        "identifier": f"geometry.cyberente.{NAME}",
                        "texture_width": 2 * TILE,
                        "texture_height": 2 * TILE,
                        "visible_bounds_width": 3,
                        "visible_bounds_height": 3,
                        "visible_bounds_offset": [0, 0.5, 0],
                    },
                    "bones": [
                        {
                            "name": "laser",
                            "binding": "c.item_slot == 'head' ? 'head' : q.item_slot_to_bone_name(c.item_slot)",
                            "pivot": [0, 0, 0],
                            "cubes": cubes,
                        },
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
                f"animation.cyberente.{NAME}.hide": {"loop": True, "bones": {"laser": {"scale": 0}}},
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
                    "materials": [{"*": "Material.default"}],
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
                    "materials": {"default": "entity_alphatest_one_sided", "enchanted": "entity_alphatest_glint"},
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


# ---------------------------------------------------------------- Texturen


def shade(rgb, factor: float) -> tuple:
    return (*(max(0, min(255, round(c * factor))) for c in rgb), 255)


def noise(x: int, y: int, seed: int) -> float:
    """Fester Pseudozufall in 0–1, damit die Textur bei jedem Lauf gleich bleibt."""
    return ((x * 73 + y * 151 + seed * 37) * 2654435761 % 2**32) / 2**32


def tile(role: str) -> list:
    """Eine Kachel: Metall leicht gekörnt, die Linse in der Mitte heller."""
    seed = list(TILES).index(role)
    rows = []
    for y in range(TILE):
        row = []
        for x in range(TILE):
            if role == "lens":
                border = min(x, y, TILE - 1 - x, TILE - 1 - y)
                row.append(shade(COLORS[role], 0.8 + 0.06 * min(border, 5)))
            else:
                row.append(shade(COLORS[role], 0.92 + 0.16 * noise(x, y, seed)))
        rows.append(row)
    return rows


def textures() -> None:
    texture = [[(0, 0, 0, 255)] * (2 * TILE) for _ in range(2 * TILE)]
    for role, (u, v) in TILES.items():
        for y, row in enumerate(tile(role)):
            texture[v + y][u : u + TILE] = row
    write_png(ROOT / f"java/assets/cyberente/textures/item/{NAME}.png", texture)
    write_png(ROOT / f"bedrock/textures/entity/{NAME}.png", texture)

    # Icon: der Kopf von vorne
    palette = {
        ".": (0, 0, 0, 0),
        "L": shade(COLORS["lens"], 1.0),
        "B": shade(COLORS["barrel"], 1.0),
        "b": shade(COLORS["barrel"], 0.8),
        "M": shade(COLORS["body"], 1.2),
        "m": shade(COLORS["body"], 1.0),
        "F": shade(COLORS["fin"], 1.0),
    }
    icon = [
        "................",
        ".......LL.......",
        ".......LL.......",
        "......BBBb......",
        "......BBBb......",
        "......BBBb......",
        "......BBBb......",
        "......BBBb......",
        "......BBBb......",
        "......BBBb......",
        "...MMMBBBbMMm...",
        ".FFMMMMMMMMMmFF.",
        ".FFMMMMMMMMMmFF.",
        ".FFMMMMMMMMMmFF.",
        "...mmmmmmmmmm...",
        "................",
    ]
    write_png(ROOT / f"bedrock/textures/item/{NAME}.png", [[palette[c] for c in row] for row in icon])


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
    textures()
    item_texture_json()
    geyser_mappings()
    print("Laserkopf erzeugt.")
