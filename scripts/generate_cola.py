#!/usr/bin/env python3
"""
Erzeugt die Cola-Flasche (Item ``cyberente:cola_potion``) für Java und Bedrock.

Das Plugin gibt einem ``minecraft:potion`` die Item-Model-Komponente ``cyberente:cola_potion``.
Java zeigt dafür ein 3D-Modell aus Quadern, Bedrock (über Geyser) dasselbe Modell als Attachable
und im Inventar ein 16×16-Icon. Die Flasche ist eine klassische Kontur-Glasflasche mit dunkler
Cola: Kronkorken, schlanker Hals, Schulter, breiter Bauch mit rotem Etikett und weißer Welle,
leichte Taille, unten wieder breiter. Bewusst ohne Schriftzug oder Markenlogo.

Erzeugt bzw. aktualisiert:

- java/assets/cyberente/models/item/models/cola_potion.json     Java-Modell (Datei-Name bleibt)
- java/assets/cyberente/textures/item/models/cola_bottle.png     Farbpalette für Java
- bedrock/models/entity/geometry.cyberente.cola_potion.geo.json  Geometrie
- bedrock/animations/cyberente.cola_potion.animation.json        Lage in Hand, auf dem Kopf usw.
- bedrock/attachables/cyberente.cola_potion.json                 Attachable
- bedrock/textures/entity/cola/cola_bottle.png                   Farbpalette für Bedrock
- bedrock/textures/item/models/cola_potion.png                   Inventar-Icon (16×16)

Item-Definition, Geyser-Mapping und der Eintrag ``cyberente.cola_potion`` in
bedrock/textures/item_texture.json bleiben unverändert.

Aufruf aus dem Repo-Hauptordner: ``python3 scripts/generate_cola.py && pnpm format``.
Keine Abhängigkeiten außer der Standardbibliothek.
"""

import json
import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------- Form

# Profil der Flasche von unten nach oben: (y von, y bis, Radius, Material) in Java-Pixeln.
# Die Flasche steht mittig auf (8, 0, 8). Jede Schicht ist im Querschnitt ein Achteck aus drei
# Quadern (siehe layer_boxes), so wirkt sie rund statt eckig.
PROFILE = [
    (0.0, 0.5, 1.875, "heel"),  # Standring aus dickem, grünlichem Glas
    (0.5, 1.0, 2.125, "fluted"),  # gerippt wie bei der echten Konturflasche
    (1.0, 3.0, 2.25, "fluted"),  # unterer Bauch
    (3.0, 3.5, 2.0, "fluted"),
    (3.5, 4.75, 1.75, "fluted"),  # Taille
    (4.75, 5.5, 2.0, "fluted"),
    (5.5, 6.25, 2.25, "cola"),
    (6.25, 8.75, 2.5, "label"),  # breitester Bauch mit Etikett
    (8.75, 9.75, 2.375, "cola"),
    (9.75, 10.5, 2.125, "fluted"),  # Schulter
    (10.5, 11.25, 1.75, "fluted"),
    (11.25, 11.75, 1.375, "cola"),  # Füllhöhe
    (11.75, 14.0, 1.0, "glass"),  # leerer Hals
    (14.0, 14.5, 1.25, "glass"),  # Mündungsring
    (14.5, 15.25, 1.375, "cap"),  # Kronkorken (gezackter Rand)
    (15.25, 15.5, 1.125, "cap_top"),
]

# Anteil des Radius, der an jeder Ecke abgeschrägt wird (auf 0,25 Pixel gerundet).
CHAMFER = 0.35

# ---------------------------------------------------------------- Textur

TEXTURE_SIZE = 64  # Texel; eine Java-UV-Einheit (1/16 der Textur) sind 4 Texel
TEXELS = TEXTURE_SIZE // 16

COLORS = {
    "cola": (0x24, 0x11, 0x0A),  # Cola, fast schwarz
    "cola_glow": (0x5A, 0x24, 0x10),  # rotbraun, wo Licht durch die Cola fällt
    "cola_edge": (0x34, 0x36, 0x20),  # Glasrand vor der Cola, grünlich
    "cola_top": (0x2E, 0x2C, 0x1A),
    "cola_shine": (0xA8, 0x98, 0x84),  # Lichtreflex auf dem Glas
    "glass": (0x9E, 0xC6, 0xA8),  # leeres, grünliches Glas
    "glass_dark": (0x6C, 0x94, 0x7A),
    "glass_top": (0x88, 0xB2, 0x94),
    "glass_shine": (0xEC, 0xF6, 0xEE),
    "heel": (0x4C, 0x60, 0x44),  # dickes Glas am Boden
    "heel_dark": (0x36, 0x46, 0x30),
    "label": (0xC8, 0x10, 0x24),
    "label_dark": (0x96, 0x0A, 0x1A),
    "wave": (0xF6, 0xF4, 0xF0),
    "cap": (0xC4, 0x1A, 0x1A),
    "cap_dark": (0x86, 0x10, 0x10),
    "cap_top": (0xD8, 0x2A, 0x26),
    "rib": (0x3E, 0x1E, 0x12),  # Rippen im Glas
}

# Felder in der Textur: Name → (u, v, Breite, Höhe) in Texeln.
# "wrap"-Felder laufen um die Flasche herum (u = Weltkoordinate), "stretch"-Felder werden über eine
# ganze Seitenfläche gezogen (Lichtreflex links), "flat"-Felder sind einfarbig.
WRAP = {
    "label": (0, 0, 64, 10),  # Etikett 2,5 Pixel hoch
    "crimp": (0, 12, 64, 3),  # Zacken des Kronkorkens
}
STRETCH = {
    "cola": (0, 16, 16, 8),
    "glass": (16, 16, 16, 8),
    "heel": (32, 16, 16, 8),
    "fluted": (48, 16, 16, 8),
}
FLAT = {
    name: (8 * i, 24, 8, 8)
    for i, name in enumerate(["cola_edge", "cola_top", "glass_dark", "glass_top", "heel_dark", "label", "cap_top", "cap"])
}

# Material einer Schicht → Feld für (Hauptseiten, Schrägen, Ober-/Unterseite)
MATERIALS = {
    "cola": ("cola", "cola_edge", "cola_top"),
    "fluted": ("fluted", "cola_edge", "cola_top"),
    "label": ("label", "label", "label"),
    "glass": ("glass", "glass_dark", "glass_top"),
    "heel": ("heel", "heel_dark", "heel_dark"),
    "cap": ("crimp", "crimp", "cap_top"),
    "cap_top": ("cap", "cap", "cap_top"),
}

# Spaltenverlauf der "stretch"-Felder (16 Texel): Rand, Glanz links, dunkle Mitte, Rand
STRETCH_COLUMNS = {
    "cola": "eggcSscccccccgge",
    "glass": "dgGHGggggggggggd",
    "heel": "dhhhHhhhhhhhhhhd",
    "fluted": "egcfSscfccfccfge",
}
STRETCH_KEYS = {
    "cola": {"e": "cola_edge", "g": "cola_glow", "c": "cola", "S": "cola_shine", "s": None},
    "glass": {"d": "glass_dark", "g": "glass", "G": None, "H": "glass_shine"},
    "heel": {"d": "heel_dark", "h": "heel", "H": "glass"},
    "fluted": {"e": "cola_edge", "g": "cola_glow", "c": "cola", "f": "rib", "S": "cola_shine", "s": None},
}


def mix(a, b, t: float):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def stretch_color(swatch: str, key: str):
    name = STRETCH_KEYS[swatch][key]
    if name is not None:
        return COLORS[name]
    if swatch in ("cola", "fluted"):  # halber Glanz
        return mix(COLORS["cola"], COLORS["cola_shine"], 0.45)
    return mix(COLORS["glass"], COLORS["glass_shine"], 0.5)


def texture():
    """Palette als Liste von Zeilen mit (r, g, b, a)."""
    pixels = [[(0, 0, 0, 0)] * TEXTURE_SIZE for _ in range(TEXTURE_SIZE)]

    def put(x: int, y: int, rgb) -> None:
        pixels[y][x] = (*rgb, 255)

    # Etikett: rot, dunkler Rand oben und unten, weiße Welle. u ist die Weltkoordinate, Periode
    # 6 Pixel = 24 Texel: auf jeder 3 Pixel breiten Hauptseite liegt genau ein Schwung, mittig.
    u0, v0, w, h = WRAP["label"]
    for ty in range(h):
        for tx in range(w):
            center = (h - 1) / 2 + 2.0 * math.sin(2 * math.pi * (tx - 8 * TEXELS) / 24)
            if ty in (0, h - 1):
                rgb = COLORS["label_dark"]
            elif abs(ty - center) <= 1.25:
                rgb = COLORS["wave"]
            else:
                rgb = COLORS["label"]
            put(u0 + tx, v0 + ty, rgb)

    # Kronkorken: Zacken abwechselnd hell und dunkel, unten ein dunkler Rand
    u0, v0, w, h = WRAP["crimp"]
    for ty in range(h):
        for tx in range(w):
            dark = ty == h - 1 or tx % 4 == 0
            put(u0 + tx, v0 + ty, COLORS["cap_dark"] if dark else COLORS["cap"])

    for swatch, (u0, v0, w, h) in STRETCH.items():
        for tx, key in enumerate(STRETCH_COLUMNS[swatch]):
            for ty in range(h):
                put(u0 + tx, v0 + ty, stretch_color(swatch, key))

    for name, (u0, v0, w, h) in FLAT.items():
        for ty in range(h):
            for tx in range(w):
                put(u0 + tx, v0 + ty, COLORS[name])

    return pixels


# ---------------------------------------------------------------- Quader


def r(value: float):
    """Rundet auf 5 Stellen; ganze Zahlen ohne Nachkommastelle (und ohne -0)."""
    value = round(value, 5) + 0.0
    return int(value) if value.is_integer() else value


def layer_boxes():
    """Liefert (von, bis, Material, innen, außen) je Quader.

    innen = Seite, die im Mittelstück liegt (wird weggelassen), außen = die Seiten, die die
    Hauptflächen der Flasche bilden (mit Lichtreflex); die übrigen sind die Schrägen.
    """
    boxes = []
    for y0, y1, radius, material in PROFILE:
        cut = round(radius * CHAMFER * 4) / 4
        inner = radius - cut
        # Mittelstück: volle Tiefe, schmaler in X
        boxes.append(((8 - inner, y0, 8 - radius), (8 + inner, y1, 8 + radius), material, None, ("north", "south")))
        # Seitenstücke: volle Breite in X, schmaler in Z
        boxes.append(((8 + inner, y0, 8 - inner), (8 + radius, y1, 8 + inner), material, "west", ("east",)))
        boxes.append(((8 - radius, y0, 8 - inner), (8 - inner, y1, 8 + inner), material, "east", ("west",)))
    return boxes


def face_uvs(lo, hi, material: str, hidden, outer):
    """UVs (Java-Einheiten 0–16) für die sichtbaren Seiten eines Quaders."""
    main, edge, top = MATERIALS[material]
    faces = {}
    for face in ("north", "east", "south", "west", "up", "down"):
        if face == hidden:
            continue
        if face in ("up", "down"):
            swatch = top
            span = None
        else:
            span = (lo[0], hi[0]) if face in ("north", "south") else (lo[2], hi[2])
            swatch = main if face in outer else edge
        if span is not None and swatch in WRAP:
            u0, v0, w, h = WRAP[swatch]
            uv = [span[0], v0 / TEXELS, span[1], (v0 + h) / TEXELS]
        elif span is not None and swatch in STRETCH:
            u0, v0, w, h = STRETCH[swatch]
            uv = [u0 / TEXELS, v0 / TEXELS, (u0 + w) / TEXELS, (v0 + h) / TEXELS]
        else:
            # einfarbig: nur die Mitte des Feldes, damit nichts vom Nachbarfeld durchblutet
            u0, v0, w, h = FLAT[swatch]
            uv = [(u0 + 2) / TEXELS, (v0 + 2) / TEXELS, (u0 + w - 2) / TEXELS, (v0 + h - 2) / TEXELS]
        faces[face] = [r(x) for x in uv]
    return faces


# ---------------------------------------------------------------- Lage (Java-Display)

# Werte wie in Blockbench. Die Flasche ist 15,5 Pixel hoch und steht auf y = 0.
DISPLAY = {
    "gui": {"rotation": [10, -25, 0], "translation": [0, 0.25, 0], "scale": [0.9, 0.9, 0.9]},
    "ground": {"translation": [0, 2, 0], "scale": [0.5, 0.5, 0.5]},
    "fixed": {"rotation": [0, 180, 0], "translation": [0, 0, 0], "scale": [0.9, 0.9, 0.9]},
    "head": {"translation": [0, 14.25, 0]},
    # In der Hand: aufrecht gehalten wie ein Getränk (75° wie bei Blöcken gleicht die Armhaltung aus)
    "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 1.5, 0.5], "scale": [0.55, 0.55, 0.55]},
    "thirdperson_lefthand": {"rotation": [75, -45, 0], "translation": [0, 1.5, 0.5], "scale": [0.55, 0.55, 0.55]},
    "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 1, 0], "scale": [0.55, 0.55, 0.55]},
    "firstperson_lefthand": {"rotation": [0, -45, 0], "translation": [0, 1, 0], "scale": [0.55, 0.55, 0.55]},
}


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


# ---------------------------------------------------------------- Java


def java_model() -> None:
    elements = []
    for lo, hi, *kind in layer_boxes():
        faces = {face: {"uv": uv, "texture": "#cola"} for face, uv in face_uvs(lo, hi, *kind).items()}
        elements.append({"from": [r(x) for x in lo], "to": [r(x) for x in hi], "faces": faces})
    model = {
        "textures": {"cola": "cyberente:item/models/cola_bottle", "particle": "cyberente:item/models/cola_bottle"},
        "elements": elements,
        "display": DISPLAY,
    }
    write_json(ROOT / "java/assets/cyberente/models/item/models/cola_potion.json", model)


# ---------------------------------------------------------------- Bedrock


def bedrock_geometry() -> None:
    # Umrechnung wie im Geyser-Konverter (und Blockbench): X gespiegelt, Mitte (8, 0, 8) → (0, 0, 0)
    cubes = []
    for lo, hi, *kind in layer_boxes():
        uv = {}
        for face, (u0, v0, u1, v1) in face_uvs(lo, hi, *kind).items():
            uv[face] = {"uv": [r(u0 * TEXELS), r(v0 * TEXELS)], "uv_size": [r((u1 - u0) * TEXELS), r((v1 - v0) * TEXELS)]}
        cubes.append(
            {
                "origin": [r(8 - hi[0]), r(lo[1]), r(lo[2] - 8)],
                "size": [r(hi[0] - lo[0]), r(hi[1] - lo[1]), r(hi[2] - lo[2])],
                "uv": uv,
            }
        )

    # Knochen wie beim Geyser-Konverter: geyser_custom hängt an Hand/Kopf, darunter je ein Knochen
    # pro Drehachse, damit die Java-Drehreihenfolge (X, dann Y, dann Z) erhalten bleibt.
    bones = [
        {
            "name": "geyser_custom",
            "binding": "c.item_slot == 'head' ? 'head' : q.item_slot_to_bone_name(c.item_slot)",
            "pivot": [0, 8, 0],
        },
        {"name": "geyser_custom_x", "parent": "geyser_custom", "pivot": [0, 8, 0]},
        {"name": "geyser_custom_y", "parent": "geyser_custom_x", "pivot": [0, 8, 0]},
        {"name": "geyser_custom_z", "parent": "geyser_custom_y", "pivot": [0, 8, 0], "cubes": cubes},
    ]
    geometry = {
        "format_version": "1.16.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.cyberente.cola_potion",
                    "texture_width": TEXTURE_SIZE,
                    "texture_height": TEXTURE_SIZE,
                    "visible_bounds_width": 4,
                    "visible_bounds_height": 4.5,
                    "visible_bounds_offset": [0, 0.75, 0],
                },
                "bones": bones,
            }
        ],
    }
    write_json(ROOT / "bedrock/models/entity/geometry.cyberente.cola_potion.geo.json", geometry)


def bedrock_bones(display: dict, main_hand: bool, factor: float = 1.0) -> dict:
    """Java-Display → Knochen geyser_custom_x/_y/_z, umgerechnet wie im Geyser-Konverter."""
    rx, ry, rz = display.get("rotation", [0, 0, 0])
    tx, ty, tz = display.get("translation", [0, 0, 0])
    scale = display.get("scale", [1, 1, 1])
    return {
        "geyser_custom_x": {
            "rotation": [r(-rx), 0, 0],
            "position": [r((-tx if main_hand else tx) * factor), r(ty * factor), r(tz * factor)],
            "scale": [r(s * factor) for s in scale],
        },
        "geyser_custom_y": {"rotation": [0, r(-ry), 0]},
        "geyser_custom_z": {"rotation": [0, 0, r(rz)]},
    }


def bedrock_animations() -> None:
    hand = {"rotation": [90, 0, 0], "position": [0, 13, -3]}
    first_person = {"rotation": [90, 60, -40], "position": [4, 10, 4], "scale": 1.5}
    prefix = "animation.cyberente.cola_potion."
    animations = {
        prefix + "thirdperson_main_hand": {
            "loop": True,
            "bones": {**bedrock_bones(DISPLAY["thirdperson_righthand"], True), "geyser_custom": hand},
        },
        prefix + "thirdperson_off_hand": {
            "loop": True,
            "bones": {**bedrock_bones(DISPLAY["thirdperson_lefthand"], False), "geyser_custom": hand},
        },
        # Kopf: Java verkleinert Kopf-Items auf 0,625
        prefix + "head": {
            "loop": True,
            "bones": {**bedrock_bones(DISPLAY["head"], True, 0.625), "geyser_custom": {"position": [0, 19.9, 0]}},
        },
        prefix + "firstperson_main_hand": {
            "loop": True,
            "bones": {**bedrock_bones(DISPLAY["firstperson_righthand"], True), "geyser_custom": first_person},
        },
        prefix + "firstperson_off_hand": {
            "loop": True,
            "bones": {**bedrock_bones(DISPLAY["firstperson_lefthand"], False), "geyser_custom": first_person},
        },
        prefix + "disable": {
            "loop": True,
            "override_previous_animation": True,
            "bones": {"geyser_custom": {"scale": 0}},
        },
    }
    write_json(
        ROOT / "bedrock/animations/cyberente.cola_potion.animation.json",
        {"format_version": "1.8.0", "animations": animations},
    )


def bedrock_attachable() -> None:
    prefix = "animation.cyberente.cola_potion."
    attachable = {
        "format_version": "1.10.0",
        "minecraft:attachable": {
            "description": {
                "identifier": "cyberente:cola_potion",
                "materials": {"default": "entity_alphatest_one_sided", "enchanted": "entity_alphatest_glint"},
                "textures": {
                    "default": "textures/entity/cola/cola_bottle",
                    "enchanted": "textures/misc/enchanted_item_glint",
                },
                "geometry": {"default": "geometry.cyberente.cola_potion"},
                "scripts": {
                    "pre_animation": [
                        "v.main_hand = c.item_slot == 'main_hand';",
                        "v.off_hand = c.item_slot == 'off_hand';",
                        "v.head = c.item_slot == 'head';",
                    ],
                    "animate": [
                        {"thirdperson_main_hand": "v.main_hand && !c.is_first_person"},
                        {"thirdperson_off_hand": "v.off_hand && !c.is_first_person"},
                        {"thirdperson_head": "v.head && !c.is_first_person"},
                        {"firstperson_main_hand": "v.main_hand && c.is_first_person"},
                        {"firstperson_off_hand": "v.off_hand && c.is_first_person"},
                        {"firstperson_head": "c.is_first_person && v.head"},
                    ],
                },
                "animations": {
                    "thirdperson_main_hand": prefix + "thirdperson_main_hand",
                    "thirdperson_off_hand": prefix + "thirdperson_off_hand",
                    "thirdperson_head": prefix + "head",
                    "firstperson_main_hand": prefix + "firstperson_main_hand",
                    "firstperson_off_hand": prefix + "firstperson_off_hand",
                    "firstperson_head": prefix + "disable",
                },
                "render_controllers": ["controller.render.item_default"],
            }
        },
    }
    write_json(ROOT / "bedrock/attachables/cyberente.cola_potion.json", attachable)


# ---------------------------------------------------------------- Icon

# 16×16 Pixel, dieselbe Flasche von vorne
ICON_ROWS = [
    "......kkkk......",
    ".....kKKKKk.....",
    ".....kkKkKk.....",
    "......NggN......",
    "......NHgN......",
    "......NHgN......",
    "......NHgN......",
    ".....OScceO.....",
    "....OeSccceO....",
    "....OrrrrwwO....",
    "....OrrwwrrO....",
    "....OwwrrrrO....",
    ".....OScceO.....",
    "....OeSccceO....",
    "....OeSccceO....",
    ".....OGGGGO.....",
]
ICON_COLORS = {
    "O": (0x16, 0x0C, 0x08),
    "N": (0x3C, 0x5A, 0x48),
    "K": COLORS["cap"],
    "k": COLORS["cap_dark"],
    "H": COLORS["glass_shine"],
    "g": COLORS["glass"],
    "c": COLORS["cola"],
    "e": COLORS["cola_edge"],
    "S": mix(COLORS["cola"], COLORS["cola_shine"], 0.55),
    "r": COLORS["label"],
    "w": COLORS["wave"],
    "G": COLORS["heel"],
}


def icon():
    clear = (0, 0, 0, 0)
    return [[(*ICON_COLORS[c], 255) if c != "." else clear for c in row] for row in ICON_ROWS]


if __name__ == "__main__":
    java_model()
    pixels = texture()
    write_png(ROOT / "java/assets/cyberente/textures/item/models/cola_bottle.png", TEXTURE_SIZE, TEXTURE_SIZE, pixels)
    write_png(ROOT / "bedrock/textures/entity/cola/cola_bottle.png", TEXTURE_SIZE, TEXTURE_SIZE, pixels)
    bedrock_geometry()
    bedrock_animations()
    bedrock_attachable()
    write_png(ROOT / "bedrock/textures/item/models/cola_potion.png", 16, 16, icon())
    print(f"Cola-Flasche erzeugt ({len(layer_boxes())} Quader).")
