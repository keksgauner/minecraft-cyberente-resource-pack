#!/usr/bin/env python3
"""
Erzeugt die Automodelle (klassisch, Sportwagen, Limousine, Kleinwagen, Bus, Raumauto; je 12 Farben) für Java
und Bedrock.

Die Modelle stehen in ``scripts/car_models.json``, einer Kopie von
``src/main/resources/storage/car-models.json`` aus dem Plugin (minecraft-cyberente): dort besteht
das Auto für Java-Spieler aus Block-Displays. Bedrock kennt keine Display-Entities, deshalb trägt ein
unsichtbarer Rüstungsständer das Item ``cyberente:<name>`` (Basis-Item ``minecraft:paper``) auf dem
Kopf. Geyser bildet es auf ein Bedrock-Item mit Attachable (3D-Modell) ab. ``<name>`` ist
``car_<farbe>`` für das klassische Auto und ``car_<modell>_<farbe>`` für die anderen.

Erzeugt bzw. aktualisiert:

- java/assets/cyberente/items/<name>.json                 Item-Definitionen
- java/assets/cyberente/models/item/car/*.json            Basismodell pro Modell + eins pro Farbe
- bedrock/models/entity/geometry.cyberente.car*.geo.json  Geometrie pro Modell
- bedrock/animations/cyberente.car.animation.json         Lage auf dem Kopf / ausblenden
- bedrock/attachables/cyberente.<name>.json               ein Attachable pro Modell und Farbe
- bedrock/render_controllers/cyberente.car.render_controllers.json
                                                          Glas halbtransparent, Rest deckend
- bedrock/textures/entity/car/car_<farbe>.png             Textur-Atlas (16×16 pro Bauteil, alle Modelle)
- bedrock/textures/item/car/car_<farbe>.png               Inventar-Icon
- bedrock/textures/item_texture.json                      Icon-Einträge cyberente.car_*
- geysermc/geyser_mappings.json                           Einträge unter minecraft:paper

Neues oder geändertes Modell: zuerst im Plugin ändern, Datei hierher kopieren, dann erzeugen.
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

# Modelle: scripts/car_models.json ist eine Kopie von src/main/resources/storage/car-models.json aus
# dem Plugin (Block-Displays für Java-Spieler). Pro Modell eine Liste von Quadern: Rolle, Mitte x/y/z,
# Größe x/y/z in Blöcken. +Z ist vorne, +X links, Y = 0 ist der Boden unter der Mitte des Autos.
_MODEL_DATA = json.loads((ROOT / "scripts/car_models.json").read_text(encoding="utf-8"))
MODELS = {
    model: [(part["role"], tuple(part["center"]), tuple(part["size"])) for part in data["parts"]]
    for model, data in _MODEL_DATA.items()
}
# Fahrerplatz (x, z): Dort ist der Sitz, auf dem der Rüstungsständer mitfährt. Auf Bedrock wird das
# Modell deshalb um den Fahrerplatz verschoben (wie die Block-Displays im Plugin, CarModel#transformation).
# Die Java-Item-Modelle bleiben mittig (Inventar), in der Welt sehen Java-Spieler die Block-Displays.
DRIVERS = {model: tuple(data["driver"]) for model, data in _MODEL_DATA.items()}
# Das klassische Auto behält die Namen von vor 3.0.6 (cyberente:car_<farbe>, geometry.cyberente.car).
DEFAULT_MODEL = "classic"

# Rolle → Kachel bzw. Java-Textur: Räder und schwarze Teile (Kühlergrill, Spoiler) sehen gleich aus.
ROLE_TILE = {"wheel": "tire", "black": "tire"}


def tile_of(role: str) -> str:
    return ROLE_TILE.get(role, role)


def base_name(model: str) -> str:
    """car (klassisch) bzw. car_<modell>: Java-Basismodell und Bedrock-Geometrie."""
    return "car" if model == DEFAULT_MODEL else f"car_{model}"


def item_name(model: str, color: str) -> str:
    """car_<farbe> (klassisch) bzw. car_<modell>_<farbe>, wie CarModel.itemModel im Plugin."""
    return f"{base_name(model)}_{color}"


# Java: Blocktexturen aus Vanilla, "body" wird pro Farbe gesetzt.
JAVA_TEXTURES = {
    "glass": "minecraft:block/light_blue_stained_glass",
    "tire": "minecraft:block/black_concrete",
    "trim": "minecraft:block/light_gray_concrete",
    "headlight": "minecraft:block/sea_lantern",
    "taillight": "minecraft:block/redstone_block",
}

# Bedrock: Atlas 64×32, jedes Bauteil eine 16×16-Kachel, die wie bei Java über die ganze Fläche
# gestreckt wird. "wheel" ist die Außenseite der Reifen (Felge).
BEDROCK_TILE = 16
BEDROCK_SLOTS = {
    "body": (0, 0),
    "glass": (16, 0),
    "tire": (32, 0),
    "trim": (48, 0),
    "headlight": (0, 16),
    "taillight": (16, 16),
    "wheel": (32, 16),
}
BEDROCK_ATLAS = (64, 32)
BEDROCK_FIXED_COLORS = {
    "glass": (0x9C, 0xC8, 0xDC),
    "tire": (0x14, 0x14, 0x16),
    "trim": (0x9A, 0x9A, 0x94),
    "headlight": (0xF4, 0xF1, 0xD0),
    "taillight": (0xC0, 0x12, 0x12),
    "wheel": (0xA8, 0xAC, 0xB0),
}
# Glas: Deckkraft innen und am Rahmen (0–255). Halbtransparent, damit man den Fahrer sieht.
GLASS_ALPHA = 80
GLASS_FRAME_ALPHA = 200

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
    for model, parts in MODELS.items():
        java_model(model, parts)


def java_model(model: str, parts) -> None:
    elements = []
    for role, (cx, cy, cz), (sx, sy, sz) in parts:
        # Vorne zeigt nach Norden (-Z), wie bei Blöcken; das Modell ist um (8, 0, 8) zentriert.
        x0, x1 = 8 - (cx + sx / 2) * JAVA_SCALE, 8 - (cx - sx / 2) * JAVA_SCALE
        z0, z1 = 8 - (cz + sz / 2) * JAVA_SCALE, 8 - (cz - sz / 2) * JAVA_SCALE
        y0, y1 = (cy - sy / 2) * JAVA_SCALE, (cy + sy / 2) * JAVA_SCALE
        faces = {
            face: {"uv": [0, 0, 16, 16], "texture": "#" + tile_of(role)}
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
    base_model = base_name(model)
    write_json(ROOT / f"java/assets/cyberente/models/item/car/{base_model}.json", base)

    for color in COLORS:
        name = item_name(model, color)
        write_json(
            ROOT / f"java/assets/cyberente/models/item/car/{name}.json",
            {"parent": f"cyberente:item/car/{base_model}", "textures": {"body": f"minecraft:block/{color}_concrete"}},
        )
        write_json(
            ROOT / f"java/assets/cyberente/items/{name}.json",
            {"model": {"type": "minecraft:model", "model": f"cyberente:item/car/{name}"}},
        )


# ---------------------------------------------------------------- Bedrock


def bedrock_face(role: str) -> dict:
    u, v = BEDROCK_SLOTS[role]
    return {"uv": [u, v], "uv_size": [BEDROCK_TILE, BEDROCK_TILE]}


def bedrock_geometry() -> None:
    for model, parts in MODELS.items():
        bedrock_model_geometry(model, parts)
    bedrock_shared()
    for model in MODELS:
        for color in COLORS:
            bedrock_attachable(model, color)


def bedrock_model_geometry(model: str, parts) -> None:
    cubes = []
    glass = []
    driver_x, driver_z = DRIVERS[model]
    for role, (cx, cy, cz), (sx, sy, sz) in parts:
        cx, cz = cx - driver_x, cz - driver_z
        # Bedrock-Modelle schauen nach -Z (links ist +X): Java-Z spiegeln. X wird mitgespiegelt
        # (Drehung um 180°), das Auto ist links und rechts gleich, man sieht davon nichts.
        origin = [r(-(cx + sx / 2) * 16), r((cy - sy / 2) * 16), r(-(cz + sz / 2) * 16)]
        size = [r(sx * 16), r(sy * 16), r(sz * 16)]
        uv = {side: bedrock_face(tile_of(role)) for side in ("north", "east", "south", "west", "up", "down")}
        if role == "wheel":
            # Räder: Felge auf den Außenseiten
            uv["east"] = uv["west"] = bedrock_face("wheel")
        cube = {"origin": origin, "size": size, "uv": uv}
        (glass if role == "glass" else cubes).append(cube)

    geometry = {
        "format_version": "1.16.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": f"geometry.cyberente.{base_name(model)}",
                    "texture_width": BEDROCK_ATLAS[0],
                    "texture_height": BEDROCK_ATLAS[1],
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
                    # Eigener Knochen: bekommt im Render-Controller das halbtransparente Material
                    {"name": "car_glass", "parent": "car", "pivot": [0, 0, 0], "cubes": glass},
                ],
            }
        ],
    }
    write_json(ROOT / f"bedrock/models/entity/geometry.cyberente.{base_name(model)}.geo.json", geometry)


def bedrock_shared() -> None:
    """Animation und Render-Controller: gleich für alle Modelle (Knochen car, car_body, car_glass)."""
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

    controllers = {
        "format_version": "1.10.0",
        "render_controllers": {
            "controller.render.cyberente.car": {
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}, {"car_glass": "Material.glass"}],
                "textures": ["Texture.default"],
            }
        },
    }
    write_json(ROOT / "bedrock/render_controllers/cyberente.car.render_controllers.json", controllers)


def bedrock_attachable(model: str, color: str) -> None:
    name = item_name(model, color)
    attachable = {
        "format_version": "1.10.0",
        "minecraft:attachable": {
            "description": {
                "identifier": f"cyberente:{name}",
                "materials": {
                    "default": "entity_alphatest_one_sided",
                    "glass": "entity_alphablend",
                    "enchanted": "entity_alphatest_glint",
                },
                "textures": {
                    "default": f"textures/entity/car/car_{color}",
                    "enchanted": "textures/misc/enchanted_item_glint",
                },
                "geometry": {"default": f"geometry.cyberente.{base_name(model)}"},
                "scripts": {
                    "pre_animation": ["v.head = c.item_slot == 'head' && !c.is_first_person;"],
                    "animate": [{"head": "v.head"}, {"hide": "!v.head"}],
                },
                "animations": {
                    "head": "animation.cyberente.car.head",
                    "hide": "animation.cyberente.car.hide",
                },
                "render_controllers": ["controller.render.cyberente.car"],
            }
        },
    }
    write_json(ROOT / f"bedrock/attachables/cyberente.{name}.json", attachable)


def noise(x: int, y: int, seed: int) -> float:
    """Feste Pseudo-Zufallszahl 0..1 pro Pixel (gleiche Ausgabe bei jedem Lauf)."""
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 0xFFFF


def shade(rgb, factor: float, alpha: int = 255) -> tuple:
    return (*(max(0, min(255, round(c * factor))) for c in rgb), alpha)


def tile(role: str, rgb) -> list:
    """16×16-Kachel eines Bauteils als Zeilen von (r, g, b, a)."""
    n = BEDROCK_TILE
    last = n - 1
    rows = []
    for y in range(n):
        row = []
        for x in range(n):
            grain = noise(x, y, len(role))
            edge = x in (0, last) or y in (0, last)
            if role in ("body", "trim"):
                # Lack bzw. Beton: leichtes Korn, Ränder etwas dunkler, oben ein heller Streifen
                factor = 0.94 + grain * 0.1
                if edge:
                    factor *= 0.82
                elif y == 1:
                    factor *= 1.12
                row.append(shade(rgb, factor))
            elif role == "glass":
                # Getöntes Glas wie Buntglas: Rahmen deckender, zwei helle Spiegelungen
                if edge:
                    row.append(shade(rgb, 0.85, GLASS_FRAME_ALPHA))
                elif x - y in (3, 4) or x - y == -6:
                    row.append(shade(rgb, 1.25, GLASS_ALPHA + 60))
                else:
                    row.append(shade(rgb, 1.0, GLASS_ALPHA))
            elif role == "tire":
                # Profil: dunkle Querrillen
                factor = 0.8 + grain * 0.4
                if y % 4 == 1:
                    factor *= 0.55
                row.append(shade(rgb, factor))
            elif role == "wheel":
                # Reifen außen, Felge mit Nabe in der Mitte
                dx, dy = x - 7.5, y - 7.5
                dist = (dx * dx + dy * dy) ** 0.5
                if dist > 7.2:
                    row.append(shade(BEDROCK_FIXED_COLORS["tire"], 0.7))
                elif dist > 4.6:
                    row.append(shade(BEDROCK_FIXED_COLORS["tire"], 0.9 + grain * 0.4))
                elif dist > 1.6:
                    spoke = abs(dx) < 0.9 or abs(dy) < 0.9
                    row.append(shade(rgb, 1.08 if spoke else 0.8))
                else:
                    row.append(shade(rgb, 0.6))
            else:
                # Lichter: heller Kern, dunklerer Rand
                dx, dy = abs(x - 7.5) / 7.5, abs(y - 7.5) / 7.5
                factor = 1.15 - 0.35 * max(dx, dy) + grain * 0.06
                row.append(shade(rgb, 0.7 if edge else factor))
        rows.append(row)
    return rows


def bedrock_textures() -> None:
    width, height = BEDROCK_ATLAS
    for color, rgb in COLORS.items():
        palette = dict(BEDROCK_FIXED_COLORS, body=rgb)
        pixels = [[(0, 0, 0, 0)] * width for _ in range(height)]
        for role, (u, v) in BEDROCK_SLOTS.items():
            for y, row in enumerate(tile(role, palette[role])):
                pixels[v + y][u : u + BEDROCK_TILE] = row
        write_png(ROOT / f"bedrock/textures/entity/car/car_{color}.png", width, height, pixels)
        write_png(ROOT / f"bedrock/textures/item/car/car_{color}.png", 16, 16, icon(rgb))


def icon(body) -> list:
    """Kleines Auto von der Seite, Front rechts, mit Licht oben und Schatten unten."""
    clear = (0, 0, 0, 0)
    colors = {
        ".": clear,
        "O": shade(body, 0.45),
        "B": shade(body, 1.0),
        "b": shade(body, 1.3),
        "D": shade(body, 0.7),
        "G": shade(BEDROCK_FIXED_COLORS["glass"], 1.0),
        "g": shade(BEDROCK_FIXED_COLORS["glass"], 1.25),
        "T": shade(BEDROCK_FIXED_COLORS["tire"], 1.0),
        "R": shade(BEDROCK_FIXED_COLORS["wheel"], 1.0),
        "H": shade(BEDROCK_FIXED_COLORS["headlight"], 1.0),
        "L": shade(BEDROCK_FIXED_COLORS["taillight"], 1.0),
        "S": shade(BEDROCK_FIXED_COLORS["trim"], 1.0),
    }
    rows = [
        "................",
        "................",
        "................",
        "....OOOOOO......",
        "...ObbbbbbO.....",
        "..ObGgGBgGGO....",
        "..OBGGgBGgGGO...",
        "OOOBBBBBBBBBBOO.",
        "ObbbbbbbbbbbbbbO",
        "OLBBBBBBBBBBBBHO",
        "ODDTTTTDDDTTTTDO",
        "OSTTRRTTSTTRRTTO",
        ".OTRRRRTOTRRRRTO",
        "..TTRRTT.TTRRTT.",
        "...TTTT...TTTT..",
        "................",
    ]
    return [[colors[c] for c in row] for row in rows]


def item_texture_json() -> None:
    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    textures = {k: v for k, v in data["texture_data"].items() if not k.startswith("cyberente.car_")}
    for model in MODELS:
        for color in COLORS:
            textures[f"cyberente.{item_name(model, color)}"] = {"textures": f"textures/item/car/car_{color}"}
    data["texture_data"] = textures
    write_json(path, data)


def geyser_mappings() -> None:
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    paper = [d for d in data["items"].get("minecraft:paper", []) if not d.get("model", "").startswith("cyberente:car_")]
    for model in MODELS:
        for color in COLORS:
            name = item_name(model, color)
            paper.append(
                {
                    "bedrock_identifier": f"cyberente:{name}",
                    "model": f"cyberente:{name}",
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
    print(f"{len(MODELS)} Automodelle in je {len(COLORS)} Farben erzeugt.")
