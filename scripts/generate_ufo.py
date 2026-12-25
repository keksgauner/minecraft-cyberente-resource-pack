#!/usr/bin/env python3
"""
Generates the UFO of the plugin (base item ``minecraft:paper``): a flying saucer with a glass dome and
a rotating ring underneath.

Java players see two item displays (transform ``FIXED``): ``cyberente:ufo`` is the hull without the
ring, ``cyberente:ufo_ring`` only the ring, which the plugin turns around the vertical axis. Both use
the convention of the car models (generate_car.py): 8 pixels per block, ``display.fixed`` scales by 2,
pixel 8 (the item's center) is at the display origin, so the model is drawn one block lower than the
ground below the UFO.

Bedrock has no display entities: an invisible armor stand (marker) wears ``cyberente:ufo`` on its head.
That attachable holds hull and ring; the ring is its own bone, turned by a looping animation.

Writes or updates:

- java/assets/cyberente/items/ufo.json, ufo_ring.json          item definitions
- java/assets/cyberente/models/item/ufo.json, ufo_ring.json    models
- java/assets/cyberente/textures/item/ufo.png                  texture atlas (both models)
- bedrock/models/entity/geometry.cyberente.ufo.geo.json        geometry
- bedrock/animations/cyberente.ufo.animation.json              on the head / spin the ring / hide
- bedrock/attachables/cyberente.ufo.json                       attachable
- bedrock/render_controllers/cyberente.ufo.render_controllers.json
                                                               translucent glass, the rest opaque
- bedrock/textures/entity/ufo.png                              texture atlas (same as Java)
- bedrock/textures/item/ufo.png                                inventory icon
- bedrock/textures/item_texture.json                           icon entry cyberente.ufo
- geysermc/geyser_mappings.json                                entry under minecraft:paper

Run from the repo root: ``python3 scripts/generate_ufo.py && pnpm format``.
No dependencies besides the standard library.
"""

import json
import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

NAME = "ufo"
RING_NAME = "ufo_ring"
IDENTIFIER = f"cyberente:{NAME}"

# Java elements may only reach from -16 to 32 and the saucer is 5 blocks wide: same half size as the
# cars, scaled back up in the display settings.
JAVA_SCALE = 8.0  # pixels per block in the Java model

# Bedrock: the origin of the geometry is the feet of the armor stand marker. Same value as the cars
# (generate_car.py): it assumes the stand rides the plugin's baby pig seat, 0.3375 blocks above the
# ground. Not checked in game: if the UFO sits too high or too low on Bedrock, change only this value.
BEDROCK_Y_OFFSET = -5.4  # pixels

SPIN_SECONDS = 2.0  # one turn of the ring on Bedrock

# ---------------------------------------------------------------- Shape
#
# All coordinates are in blocks relative to the ground below the UFO's center: +Z is the front, +X the
# left side, Y goes up. A part is (role, x range, y range, z range, faces); faces = None means all six.
# Flat parts (a range of size 0) are single-sided glass panes, seen from outside only, so players in
# the dome have a free view.

SIDES = ("north", "east", "south", "west", "up", "down")


def disc(radius: float) -> list:
    """A stepped, roughly octagonal disc as non-overlapping rectangles (x0, x1, z0, z1)."""
    a, b = 0.4 * radius, 0.8 * radius
    return [
        (-a, a, -radius, radius),
        (-b, -a, -b, b),
        (a, b, -b, b),
        (-radius, -b, -a, a),
        (b, radius, -a, a),
    ]


def outline(radius: float) -> list:
    """The outer edge of disc(radius) as (normal axis, sign, distance, from, to)."""
    a, b = 0.4 * radius, 0.8 * radius
    steps = [(radius, -a, a), (b, a, b), (b, -b, -a), (a, b, radius), (a, -radius, -b)]
    return [(axis, sign, distance, t0, t1) for axis in "xz" for sign in (1, -1) for distance, t0, t1 in steps]


def subtract(rect, hole) -> list:
    """The parts of a rectangle outside another one."""
    x0, x1, z0, z1 = rect
    hx0, hx1, hz0, hz1 = max(x0, hole[0]), min(x1, hole[1]), max(z0, hole[2]), min(z1, hole[3])
    if hx0 >= hx1 or hz0 >= hz1:
        return [rect]
    pieces = [(x0, hx0, z0, z1), (hx1, x1, z0, z1), (hx0, hx1, z0, hz0), (hx0, hx1, hz1, z1)]
    return [p for p in pieces if p[1] - p[0] > 1e-9 and p[3] - p[2] > 1e-9]


def slab(role: str, radius: float, y0: float, y1: float) -> list:
    """A solid disc."""
    return [(role, (x0, x1), (y0, y1), (z0, z1), None) for x0, x1, z0, z1 in disc(radius)]


def edge_box(axis: str, sign: int, outer: float, depth: float, t0: float, t1: float) -> tuple:
    """(x range, z range) of a box along an outline segment, from outer - depth to outer."""
    normal = tuple(sorted((sign * (outer - depth), sign * outer)))
    return (normal, (t0, t1)) if axis == "x" else ((t0, t1), normal)


def base_ring(radius: float, y0: float, y1: float, thickness: float) -> list:
    """The metal ring at the foot of the dome."""
    parts = []
    for axis, sign, distance, t0, t1 in outline(radius):
        x, z = edge_box(axis, sign, distance, thickness, t0, t1)
        parts.append(("trim", x, (y0, y1), z, None))
    return parts


def dome() -> list:
    """The glass dome as a hollow shell: walls of each tier and the roof between two tiers."""
    tiers = [(1.5, 1.15, 1.75), (1.2, 1.75, 2.2), (0.75, 2.2, 2.5)]  # radius, y0, y1
    face_of = {("x", 1): "+x", ("x", -1): "-x", ("z", 1): "+z", ("z", -1): "-z"}
    parts = []
    for index, (radius, y0, y1) in enumerate(tiers):
        for axis, sign, distance, t0, t1 in outline(radius):
            x, z = edge_box(axis, sign, distance, 0, t0, t1)
            parts.append(("glass", x, (y0, y1), z, (face_of[axis, sign],)))
        roof = disc(radius)
        if index + 1 < len(tiers):
            for hole in disc(tiers[index + 1][0]):
                roof = [piece for rect in roof for piece in subtract(rect, hole)]
        parts += [("glass", (x0, x1), (y1, y1), (z0, z1), ("+y",)) for x0, x1, z0, z1 in roof]
    return parts


def rim_lights(radius: float) -> list:
    """Twelve small coloured lights around the rim, 1/16 block proud of it."""
    b = 0.8 * radius
    # (normal axis, sign, distance of the rim face, position along the face)
    places = [(axis, sign, radius, 0.0) for axis in "xz" for sign in (1, -1)]
    places += [(axis, sign, b, t) for axis in "xz" for sign in (1, -1) for t in (-0.6 * radius, 0.6 * radius)]

    def angle(place) -> float:
        axis, sign, distance, t = place
        x, z = (sign * distance, t) if axis == "x" else (t, sign * distance)
        return math.atan2(z, x)

    parts = []
    for index, (axis, sign, distance, t) in enumerate(sorted(places, key=angle)):
        role = ("red", "yellow", "blue")[index % 3]
        x, z = edge_box(axis, sign, distance + 0.0625, 0.125, t - 0.125, t + 0.125)
        parts.append((role, x, (0.6875, 0.8125), z, None))
    return parts


def ring_lights() -> list:
    """Eight glowing lights under the ring, alternating cyan and green so the rotation shows."""
    parts = []
    for index in range(8):
        angle = math.radians(45 * index)
        x, z = 1.25 * math.cos(angle), 1.25 * math.sin(angle)
        role = "cyan" if index % 2 == 0 else "green"
        parts.append((role, (x - 0.125, x + 0.125), (0.25, 0.35), (z - 0.125, z + 0.125), None))
    return parts


RIM_RADIUS = 2.4375  # plus the lights: 2.5

HULL = (
    slab("hull_dark", 1.9, 0.5, 0.65)
    + slab("hull", RIM_RADIUS, 0.65, 0.85)
    + slab("hull", 2.1, 0.85, 1.0)
    + rim_lights(RIM_RADIUS)
    + base_ring(1.5, 1.0, 1.15, 0.125)
    + dome()
)
# Only here is the lower step of the ring below y 0.35, so it stays clear of the lights
RING = slab("dark", 1.5, 0.35, 0.5) + slab("dark", 1.0, 0.2, 0.35) + ring_lights()

GLOWING = {"red", "yellow", "blue", "cyan", "green"}

# ---------------------------------------------------------------- Textures

TILE = 16
ATLAS = 64
ROLES = ["hull", "hull_dark", "trim", "glass", "dark", "red", "yellow", "blue", "cyan", "green"]
SLOTS = {role: (index % 4 * TILE, index // 4 * TILE) for index, role in enumerate(ROLES)}
COLORS = {
    "hull": (0xBC, 0xC2, 0xCA),
    "hull_dark": (0x7C, 0x82, 0x8C),
    "trim": (0x93, 0x99, 0xA3),
    "glass": (0xA8, 0xE0, 0xF0),
    "dark": (0x34, 0x39, 0x44),
    "red": (0xFF, 0x3B, 0x30),
    "yellow": (0xFF, 0xD6, 0x2E),
    "blue": (0x3D, 0x7B, 0xFF),
    "cyan": (0x30, 0xF2, 0xFF),
    "green": (0x4C, 0xFF, 0x6A),
}
# Glass: opacity inside and at the frame (0-255), translucent so the players stay visible
GLASS_ALPHA = 60
GLASS_FRAME_ALPHA = 130


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")


def write_png(path: Path, pixels) -> None:
    """pixels: list of rows, each a list of (r, g, b, a)."""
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
    return round(value, 4) + 0.0  # no "-0.0"


def shade(rgb, factor: float, alpha: int = 255) -> tuple:
    return (*(max(0, min(255, round(c * factor))) for c in rgb), alpha)


def noise(x: int, y: int, seed: int) -> float:
    """Fixed pseudo random number in 0..1, so every run writes the same texture."""
    return ((x * 73 + y * 151 + seed * 37) * 2654435761 % 2**32) / 2**32


def tile(role: str) -> list:
    """One 16×16 tile: grained metal, framed glass or a light with a bright center."""
    rows = []
    for y in range(TILE):
        row = []
        for x in range(TILE):
            edge = min(x, y, TILE - 1 - x, TILE - 1 - y)
            if role == "glass":
                if edge == 0:
                    row.append(shade(COLORS[role], 0.9, GLASS_FRAME_ALPHA))
                elif x - y in (3, 4):
                    row.append(shade(COLORS[role], 1.25, GLASS_ALPHA + 50))
                else:
                    row.append(shade(COLORS[role], 1.0, GLASS_ALPHA))
            elif role in GLOWING:
                row.append(shade(COLORS[role], 0.85 + 0.07 * min(edge, 5)))
            else:
                factor = 0.95 + 0.1 * noise(x, y, ROLES.index(role))
                row.append(shade(COLORS[role], factor * (0.85 if edge == 0 else 1.0)))
        rows.append(row)
    return rows


def textures() -> None:
    atlas = [[(0, 0, 0, 0)] * ATLAS for _ in range(ATLAS)]
    for role, (u, v) in SLOTS.items():
        for y, row in enumerate(tile(role)):
            atlas[v + y][u : u + TILE] = row
    write_png(ROOT / f"java/assets/cyberente/textures/item/{NAME}.png", atlas)
    write_png(ROOT / f"bedrock/textures/entity/{NAME}.png", atlas)

    # Icon: the saucer from the side
    palette = {
        ".": (0, 0, 0, 0),
        "G": shade(COLORS["glass"], 1.0),
        "g": shade(COLORS["glass"], 1.2),
        "T": shade(COLORS["trim"], 1.0),
        "H": shade(COLORS["hull"], 1.0),
        "h": shade(COLORS["hull_dark"], 1.0),
        "D": shade(COLORS["dark"], 1.0),
        "R": shade(COLORS["red"], 1.0),
        "Y": shade(COLORS["yellow"], 1.0),
        "B": shade(COLORS["blue"], 1.0),
        "C": shade(COLORS["cyan"], 1.0),
        "N": shade(COLORS["green"], 1.0),
    }
    icon = [
        "................",
        "................",
        "................",
        "......GGGG......",
        ".....GgGGGG.....",
        "....GgGGGGGG....",
        "....GGGGGGGG....",
        "...TTTTTTTTTT...",
        ".HHHHHHHHHHHHHH.",
        "HRHHYHHBBHHRHHYH",
        ".hhhhhhhhhhhhhh.",
        "...hhhhhhhhhh...",
        "....DCDNDCDN....",
        ".....DDDDDD.....",
        "................",
        "................",
    ]
    write_png(ROOT / f"bedrock/textures/item/{NAME}.png", [[palette[c] for c in row] for row in icon])


# ---------------------------------------------------------------- Java

# Front points north (-Z) like the cars: x and z are mirrored
JAVA_FACES = {"+x": "west", "-x": "east", "+y": "up", "-y": "down", "+z": "north", "-z": "south"}


def java_element(part) -> dict:
    role, (x0, x1), (y0, y1), (z0, z1), faces = part
    u, v = (c * 16 / ATLAS for c in SLOTS[role])  # Java UVs are in 16ths of the texture
    size = TILE * 16 / ATLAS
    sides = SIDES if faces is None else [JAVA_FACES[face] for face in faces]
    element = {
        "from": [r(8 - x1 * JAVA_SCALE), r(y0 * JAVA_SCALE), r(8 - z1 * JAVA_SCALE)],
        "to": [r(8 - x0 * JAVA_SCALE), r(y1 * JAVA_SCALE), r(8 - z0 * JAVA_SCALE)],
        "faces": {side: {"uv": [u, v, u + size, v + size], "texture": "#ufo"} for side in sides},
    }
    if role in GLOWING:
        element["shade"] = False
        element["light_emission"] = 15
    return element


def java_model(name: str, parts) -> None:
    write_json(
        ROOT / f"java/assets/cyberente/models/item/{name}.json",
        {
            "textures": {"ufo": f"cyberente:item/{NAME}", "particle": "#ufo"},
            "elements": [java_element(part) for part in parts],
            "display": {
                "gui": {"rotation": [30, 225, 0], "scale": [0.36, 0.36, 0.36]},
                "ground": {"translation": [0, 2, 0], "scale": [0.25, 0.25, 0.25]},
                # Item display in the plugin: twice the model, so full size
                "fixed": {"scale": [2, 2, 2]},
                "head": {"scale": [2, 2, 2]},
                "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.25, 0.25, 0.25]},
                "thirdperson_lefthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.25, 0.25, 0.25]},
                "firstperson_righthand": {"rotation": [0, 45, 0], "scale": [0.25, 0.25, 0.25]},
                "firstperson_lefthand": {"rotation": [0, 225, 0], "scale": [0.25, 0.25, 0.25]},
            },
        },
    )
    write_json(
        ROOT / f"java/assets/cyberente/items/{name}.json",
        {"model": {"type": "minecraft:model", "model": f"cyberente:item/{name}"}},
    )


# ---------------------------------------------------------------- Bedrock

# Bedrock models look north (-Z), and in the geometry file "east" is the face at the smallest x
BEDROCK_FACES = {"+x": "east", "-x": "west", "+y": "up", "-y": "down", "+z": "north", "-z": "south"}


def bedrock_cube(part) -> dict:
    role, (x0, x1), (y0, y1), (z0, z1), faces = part
    sides = SIDES if faces is None else [BEDROCK_FACES[face] for face in faces]
    return {
        "origin": [r(-x1 * 16), r(y0 * 16), r(-z1 * 16)],
        "size": [r((x1 - x0) * 16), r((y1 - y0) * 16), r((z1 - z0) * 16)],
        "uv": {side: {"uv": list(SLOTS[role]), "uv_size": [TILE, TILE]} for side in sides},
    }


def bedrock_geometry() -> None:
    def bone(name: str, parts) -> dict:
        return {"name": name, "parent": NAME, "pivot": [0, 0, 0], "cubes": [bedrock_cube(p) for p in parts]}

    write_json(
        ROOT / f"bedrock/models/entity/geometry.cyberente.{NAME}.geo.json",
        {
            "format_version": "1.16.0",
            "minecraft:geometry": [
                {
                    "description": {
                        "identifier": f"geometry.cyberente.{NAME}",
                        "texture_width": ATLAS,
                        "texture_height": ATLAS,
                        "visible_bounds_width": 7,
                        "visible_bounds_height": 4,
                        "visible_bounds_offset": [0, 1, 0],
                    },
                    "bones": [
                        {
                            "name": NAME,
                            "binding": "c.item_slot == 'head' ? 'head' : q.item_slot_to_bone_name(c.item_slot)",
                            "pivot": [0, 0, 0],
                        },
                        bone("ufo_hull", [p for p in HULL if p[0] != "glass"]),
                        # Its pivot is on the vertical axis: the ring turns in place
                        bone("ufo_ring", RING),
                        # Own bone: gets the translucent material in the render controller
                        bone("ufo_glass", [p for p in HULL if p[0] == "glass"]),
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
                # On the head of the armor stand: full size, at the height of the ground
                f"animation.cyberente.{NAME}.head": {
                    "loop": True,
                    "bones": {NAME: {"position": [0, BEDROCK_Y_OFFSET, 0]}},
                },
                f"animation.cyberente.{NAME}.spin": {
                    "loop": True,
                    "animation_length": SPIN_SECONDS,
                    "bones": {"ufo_ring": {"rotation": {"0.0": [0, 0, 0], str(SPIN_SECONDS): [0, 360, 0]}}},
                },
                # In the hand or in first person: do not show it (5 blocks wide)
                f"animation.cyberente.{NAME}.hide": {"loop": True, "bones": {NAME: {"scale": 0}}},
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
                    "materials": [{"*": "Material.default"}, {"ufo_glass": "Material.glass"}],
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
                        "animate": [{"head": "v.head"}, {"spin": "v.head"}, {"hide": "!v.head"}],
                    },
                    "animations": {
                        "head": f"animation.cyberente.{NAME}.head",
                        "spin": f"animation.cyberente.{NAME}.spin",
                        "hide": f"animation.cyberente.{NAME}.hide",
                    },
                    "render_controllers": [f"controller.render.cyberente.{NAME}"],
                }
            },
        },
    )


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
    java_model(NAME, HULL)
    java_model(RING_NAME, RING)
    bedrock_geometry()
    bedrock_attachable()
    textures()
    item_texture_json()
    geyser_mappings()
    print("UFO generated.")
