#!/usr/bin/env python3
"""
Erzeugt das Auto-Modell (12 Farben) für Java und Bedrock.

Die Maße stammen aus dem Plugin (minecraft-cyberente, vehicles/CarModel.java): dort besteht das
Auto für Java-Spieler aus Block-Displays. Bedrock kennt keine Display-Entities, deshalb trägt ein
unsichtbarer Rüstungsständer das Item ``cyberente:car_<farbe>`` (Basis-Item ``minecraft:paper``)
auf dem Kopf. Geyser bildet es auf ein Bedrock-Item mit Attachable (3D-Modell) ab.

Erzeugt bzw. aktualisiert:

- java/assets/cyberente/items/car_<farbe>.json            Item-Definitionen
- java/assets/cyberente/models/item/car/*.json            Basismodell + ein Modell pro Farbe
- bedrock/models/entity/geometry.cyberente.car.geo.json   Geometrie
- bedrock/animations/cyberente.car.animation.json         Lage auf dem Kopf / ausblenden
- bedrock/attachables/cyberente.car_<farbe>.json          ein Attachable pro Farbe
- bedrock/textures/entity/car/car_<farbe>.png             Farbpalette als Textur
- bedrock/textures/item/car/car_<farbe>.png               Inventar-Icon
- bedrock/textures/item_texture.json                      Icon-Einträge cyberente.car_*
- geysermc/geyser_mappings.json                           Einträge unter minecraft:paper

Aufruf aus dem Repo-Hauptordner: ``python3 scripts/generate_car.py && pnpm format``.
Keine Abhängigkeiten außer der Standardbibliothek.
"""

import json
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Farbe → (Java-Block für die Karosserie, RGB für Bedrock). Namen wie Material.<FARBE>_CONCRETE im
# Plugin: das Plugin bildet RED_CONCRETE auf cyberente:car_red ab.
COLORS = {
    "red": (0x8E, 0x20, 0x20),
    "blue": (0x2C, 0x2E, 0x8F),
    "light_blue": (0x23, 0x89, 0xC6),
    "green": (0x49, 0x5B, 0x24),
    "yellow": (0xF0, 0xAF, 0x15),
    "orange": (0xE0, 0x61, 0x00),
    "purple": (0x64, 0x20, 0x9C),
    "pink": (0xD5, 0x65, 0x8E),
    "black": (0x10, 0x12, 0x16),
    "white": (0xCF, 0xD5, 0xD6),
    "gray": (0x36, 0x39, 0x3D),
    "cyan": (0x15, 0x77, 0x88),
}

# Teile: (Rolle, Mitte x/y/z, Größe x/y/z) in Blöcken, wie in CarModel.PARTS.
# +Z ist vorne, +X links, Y = 0 ist der Boden unter der Mitte des Autos.
PARTS = [
    ("body", (0, 0.5, 0), (1.5, 0.6, 3.0)),  # Unterbau
    ("body", (0, 0.85, 0.95), (1.5, 0.1, 1.1)),  # Motorhaube
    ("body", (0, 0.85, -1.15), (1.5, 0.1, 0.7)),  # Kofferraum
    ("body", (0, 1.85, -0.25), (1.4, 0.1, 1.3)),  # Dach
    ("glass", (0, 1.325, -0.25), (1.4, 0.95, 1.3)),  # Kabine
    ("tire", (0.76, 0.25, 1.0), (0.2, 0.5, 0.5)),
    ("tire", (-0.76, 0.25, 1.0), (0.2, 0.5, 0.5)),
    ("tire", (0.76, 0.25, -1.0), (0.2, 0.5, 0.5)),
    ("tire", (-0.76, 0.25, -1.0), (0.2, 0.5, 0.5)),
    ("trim", (0, 0.3, 1.55), (1.55, 0.12, 0.1)),  # Stoßstange vorne
    ("trim", (0, 0.3, -1.55), (1.55, 0.12, 0.1)),  # Stoßstange hinten
    ("tire", (0, 0.55, 1.52), (0.6, 0.2, 0.04)),  # Kühlergrill
    ("headlight", (0.5, 0.65, 1.52), (0.3, 0.15, 0.05)),
    ("headlight", (-0.5, 0.65, 1.52), (0.3, 0.15, 0.05)),
    ("taillight", (0.5, 0.65, -1.52), (0.3, 0.15, 0.05)),
    ("taillight", (-0.5, 0.65, -1.52), (0.3, 0.15, 0.05)),
]

# Java: Blocktexturen aus Vanilla, "body" wird pro Farbe gesetzt.
JAVA_TEXTURES = {
    "glass": "minecraft:block/light_blue_stained_glass",
    "tire": "minecraft:block/black_concrete",
    "trim": "minecraft:block/light_gray_concrete",
    "headlight": "minecraft:block/sea_lantern",
    "taillight": "minecraft:block/redstone_block",
}

# Bedrock: Palette 16×16, jede Rolle ein 4×4-Feld (benutzt wird die Mitte 2×2).
BEDROCK_SLOTS = {
    "body": (0, 0),
    "glass": (4, 0),
    "tire": (8, 0),
    "trim": (12, 0),
    "headlight": (0, 4),
    "taillight": (4, 4),
}
BEDROCK_FIXED_COLORS = {
    "glass": (0x9C, 0xC8, 0xDC),
    "tire": (0x14, 0x14, 0x16),
    "trim": (0x9A, 0x9A, 0x94),
    "headlight": (0xF4, 0xF1, 0xD0),
    "taillight": (0xC0, 0x12, 0x12),
}

# Java-Elemente dürfen nur von -16 bis 32 reichen, das Auto ist 3,2 Blöcke lang: das Java-Modell
# ist halb so groß und wird in den Display-Einstellungen wieder vergrößert.
JAVA_SCALE = 8.0  # Pixel pro Block im Java-Modell (16 = Originalgröße)

# Bedrock: Ursprung der Geometrie sind die Füße des Rüstungsständers (Marker). Der Ständer fährt
# als Passagier des Sitz-Schweins mit. Geyser setzt ihn auf Hitbox-Höhe des Baby-Schweins × 0,75
# = 0,45 × 0,75 = 0,3375 Blöcke über den Boden (EntityUtils.updateMountOffset; das SCALE-Attribut
# des Sitzes ändert dort nur die gezeichnete Größe, Marker haben keinen eigenen Versatz). Das
# Modell wird um so viel nach unten verschoben. Auf Java wären es 0,634 Blöcke, Java-Spieler sehen
# den Ständer aber nicht. Sitzt das Auto auf Bedrock zu hoch oder zu tief, nur diesen Wert anpassen
# und neu erzeugen.
BEDROCK_Y_OFFSET = -5.4  # Pixel


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")


def write_png(path: Path, width: int, height: int, pixels) -> None:
    """pixels: Liste von Zeilen, jede Zeile Liste von (r, g, b, a)."""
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


# ---------------------------------------------------------------- Java


def java_models() -> None:
    elements = []
    for role, (cx, cy, cz), (sx, sy, sz) in PARTS:
        # Vorne zeigt nach Norden (-Z), wie bei Blöcken; das Modell ist um (8, 0, 8) zentriert.
        x0, x1 = 8 - (cx + sx / 2) * JAVA_SCALE, 8 - (cx - sx / 2) * JAVA_SCALE
        z0, z1 = 8 - (cz + sz / 2) * JAVA_SCALE, 8 - (cz - sz / 2) * JAVA_SCALE
        y0, y1 = (cy - sy / 2) * JAVA_SCALE, (cy + sy / 2) * JAVA_SCALE
        faces = {
            face: {"uv": [0, 0, 16, 16], "texture": "#" + role}
            for face in ("north", "east", "south", "west", "up", "down")
        }
        elements.append({"from": [r(x0), r(y0), r(z0)], "to": [r(x1), r(y1), r(z1)], "faces": faces})

    base = {
        "textures": dict(JAVA_TEXTURES, particle="#body"),
        "elements": elements,
        "display": {
            "gui": {"rotation": [30, 225, 0], "translation": [0, 1, 0], "scale": [0.6, 0.6, 0.6]},
            "ground": {"translation": [0, 2, 0], "scale": [0.5, 0.5, 0.5]},
            "fixed": {"scale": [2, 2, 2]},
            "head": {"scale": [2, 2, 2]},
            "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.4, 0.4, 0.4]},
            "thirdperson_lefthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.4, 0.4, 0.4]},
            "firstperson_righthand": {"rotation": [0, 45, 0], "scale": [0.4, 0.4, 0.4]},
            "firstperson_lefthand": {"rotation": [0, 225, 0], "scale": [0.4, 0.4, 0.4]},
        },
    }
    write_json(ROOT / "java/assets/cyberente/models/item/car/car.json", base)

    for color in COLORS:
        write_json(
            ROOT / f"java/assets/cyberente/models/item/car/car_{color}.json",
            {"parent": "cyberente:item/car/car", "textures": {"body": f"minecraft:block/{color}_concrete"}},
        )
        write_json(
            ROOT / f"java/assets/cyberente/items/car_{color}.json",
            {"model": {"type": "minecraft:model", "model": f"cyberente:item/car/car_{color}"}},
        )


# ---------------------------------------------------------------- Bedrock


def bedrock_geometry() -> None:
    cubes = []
    for role, (cx, cy, cz), (sx, sy, sz) in PARTS:
        # Bedrock-Modelle schauen nach -Z (links ist +X): Java-Z spiegeln. X wird mitgespiegelt
        # (Drehung um 180°), das Auto ist links und rechts gleich, man sieht davon nichts.
        origin = [r(-(cx + sx / 2) * 16), r((cy - sy / 2) * 16), r(-(cz + sz / 2) * 16)]
        size = [r(sx * 16), r(sy * 16), r(sz * 16)]
        u, v = BEDROCK_SLOTS[role]
        face = {"uv": [u + 1, v + 1], "uv_size": [2, 2]}
        cubes.append(
            {
                "origin": origin,
                "size": size,
                "uv": {side: dict(face) for side in ("north", "east", "south", "west", "up", "down")},
            }
        )

    geometry = {
        "format_version": "1.16.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.cyberente.car",
                    "texture_width": 16,
                    "texture_height": 16,
                    "visible_bounds_width": 5,
                    "visible_bounds_height": 4,
                    "visible_bounds_offset": [0, 1, 0],
                },
                "bones": [
                    {
                        "name": "car",
                        "binding": "c.item_slot == 'head' ? 'head' : q.item_slot_to_bone_name(c.item_slot)",
                        "pivot": [0, 0, 0],
                    },
                    {"name": "car_body", "parent": "car", "pivot": [0, 0, 0], "cubes": cubes},
                ],
            }
        ],
    }
    write_json(ROOT / "bedrock/models/entity/geometry.cyberente.car.geo.json", geometry)

    animations = {
        "format_version": "1.8.0",
        "animations": {
            # Auf dem Kopf des Rüstungsständers: in Originalgröße, Räder auf dem Boden
            "animation.cyberente.car.head": {
                "loop": True,
                "bones": {"car": {"position": [0, BEDROCK_Y_OFFSET, 0]}},
            },
            # In der Hand oder in der Ego-Perspektive: nicht zeigen (3 Blöcke lang)
            "animation.cyberente.car.hide": {
                "loop": True,
                "bones": {"car": {"scale": 0}},
            },
        },
    }
    write_json(ROOT / "bedrock/animations/cyberente.car.animation.json", animations)

    for color in COLORS:
        attachable = {
            "format_version": "1.10.0",
            "minecraft:attachable": {
                "description": {
                    "identifier": f"cyberente:car_{color}",
                    "materials": {"default": "entity_alphatest_one_sided", "enchanted": "entity_alphatest_glint"},
                    "textures": {
                        "default": f"textures/entity/car/car_{color}",
                        "enchanted": "textures/misc/enchanted_item_glint",
                    },
                    "geometry": {"default": "geometry.cyberente.car"},
                    "scripts": {
                        "pre_animation": ["v.head = c.item_slot == 'head' && !c.is_first_person;"],
                        "animate": [{"head": "v.head"}, {"hide": "!v.head"}],
                    },
                    "animations": {
                        "head": "animation.cyberente.car.head",
                        "hide": "animation.cyberente.car.hide",
                    },
                    "render_controllers": ["controller.render.item_default"],
                }
            },
        }
        write_json(ROOT / f"bedrock/attachables/cyberente.car_{color}.json", attachable)


def bedrock_textures() -> None:
    for color, rgb in COLORS.items():
        palette = dict(BEDROCK_FIXED_COLORS, body=rgb)
        pixels = [[(0, 0, 0, 0)] * 16 for _ in range(16)]
        for role, (u, v) in BEDROCK_SLOTS.items():
            for y in range(v, v + 4):
                for x in range(u, u + 4):
                    pixels[y][x] = (*palette[role], 255)
        write_png(ROOT / f"bedrock/textures/entity/car/car_{color}.png", 16, 16, pixels)
        write_png(ROOT / f"bedrock/textures/item/car/car_{color}.png", 16, 16, icon(rgb))


def icon(body) -> list:
    """Kleines Auto von der Seite, Front rechts."""
    clear = (0, 0, 0, 0)
    colors = {
        ".": clear,
        "B": (*body, 255),
        "G": (*BEDROCK_FIXED_COLORS["glass"], 255),
        "T": (*BEDROCK_FIXED_COLORS["tire"], 255),
        "H": (*BEDROCK_FIXED_COLORS["headlight"], 255),
        "L": (*BEDROCK_FIXED_COLORS["taillight"], 255),
        "S": (*BEDROCK_FIXED_COLORS["trim"], 255),
    }
    rows = [
        "................",
        "................",
        "................",
        "................",
        "....BBBBBB......",
        "...BGGGBGGB.....",
        "...BGGGBGGGB....",
        ".BBBBBBBBBBBBBB.",
        ".LBBBBBBBBBBBBH.",
        ".BBBBBBBBBBBBBB.",
        ".SSTTSSSSSSTTSS.",
        "...TT......TT...",
        "................",
        "................",
        "................",
        "................",
    ]
    return [[colors[c] for c in row] for row in rows]


def item_texture_json() -> None:
    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    textures = {k: v for k, v in data["texture_data"].items() if not k.startswith("cyberente.car_")}
    for color in COLORS:
        textures[f"cyberente.car_{color}"] = {"textures": f"textures/item/car/car_{color}"}
    data["texture_data"] = textures
    write_json(path, data)


def geyser_mappings() -> None:
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    paper = [d for d in data["items"].get("minecraft:paper", []) if not d.get("model", "").startswith("cyberente:car_")]
    for color in COLORS:
        paper.append(
            {
                "bedrock_identifier": f"cyberente:car_{color}",
                "model": f"cyberente:car_{color}",
                "type": "definition",
                "bedrock_options": {"allow_offhand": False},
            }
        )
    data["items"]["minecraft:paper"] = paper
    write_json(path, data)


if __name__ == "__main__":
    java_models()
    bedrock_geometry()
    bedrock_textures()
    item_texture_json()
    geyser_mappings()
    print(f"Auto in {len(COLORS)} Farben erzeugt.")
