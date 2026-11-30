# 🦆 CyberEnte-Resource-Pack - Server-Resource-Pack

[![Release](https://img.shields.io/github/v/release/keksgauner/minecraft-cyberente-resource-pack?label=Release&style=for-the-badge)](https://github.com/keksgauner/minecraft-cyberente-resource-pack/releases)
[![License](https://img.shields.io/github/license/keksgauner/minecraft-cyberente-resource-pack?style=for-the-badge)](https://github.com/keksgauner/minecraft-cyberente-resource-pack/blob/main/LICENSE)

> 🛠️ Das **CyberEnte-Resource-Pack**!
> 🍞 Dieses Pack wurde für den privaten CyberEnte-Server entwickelt und bringt eigene Items wie Brote, Cola, das Auto (`/vehicle`) und wehende Flaggen für Bedrock ins Spiel.

---

## 👥 Autoren

- 🐤 [@CyberEnte](https://www.github.com/cyberente)
- 🍪 [@KeksGauner](https://www.github.com/keksgauner)

---

## 📂 Ordnerstruktur

- 📁 **`bedrock/`** – Texturenpack für **Minecraft Bedrock Edition**
- 📁 **`geysermc/`** – Mappings und Anpassungen für **GeyserMC**
- 📁 **`images/`** – Sonstige Bilder und Vorschau-Screenshots
- 📁 **`java/`** – Texturenpack für **Minecraft Java Edition**
- 📁 **`scripts/`** – Generatoren: `generate_car.py` (Auto), `generate_cola.py` (Cola-Flasche), `generate_flags.py` (Flaggen); Aufruf über `pnpm generate`

---

### 🚗 Auto

Das Auto gibt es in 12 Farben als Item `cyberente:car_<farbe>` (Basis-Item `minecraft:paper`). Java-Spieler sehen im Spiel weiterhin das Auto aus Block-Displays; das Item-Modell ist dasselbe Auto in halber Größe. Bedrock-Spieler sehen statt der Block-Displays einen unsichtbaren Rüstungsständer, der das Item auf dem Kopf trägt; Geyser zeigt dafür das 3D-Modell (Attachable) an.

Alle Auto-Dateien werden erzeugt, nicht von Hand bearbeitet:

```sh
pnpm generate:car && pnpm format
```

Die Maße stammen aus `vehicles/CarModel.java` im Plugin. Sitzt das Auto auf Bedrock zu hoch oder zu tief, `BEDROCK_Y_OFFSET` in `scripts/generate_car.py` anpassen und neu erzeugen.

### 🥤 Cola

Die Cola ist ein Trank (`minecraft:potion`) mit dem Item-Modell `cyberente:cola_potion`. Sie sieht aus wie eine klassische Kontur-Glasflasche: roter Kronkorken, schlanker Hals aus grünlichem Glas, gerippter Körper mit Taille und breitem Bauch, dunkle Cola und ein rotes Etikett mit weißer Welle (ohne Schriftzug oder Logo). Java zeigt das 3D-Modell überall, auch im Inventar; Bedrock zeigt es in der Hand und auf dem Kopf (Attachable) und im Inventar ein 16×16-Icon.

Modell, Farbpalette, Bedrock-Geometrie, Animationen, Attachable und Icon werden erzeugt, nicht von Hand bearbeitet:

```sh
pnpm generate:cola && pnpm format
```

Die Form steht als Liste von Schichten (`PROFILE`) im Skript, die Lage in Hand, Inventar usw. in `DISPLAY`; die Bedrock-Animationen werden daraus umgerechnet.

### 🏳️ Flaggen

Java-Spieler sehen die Flaggen als Block-Displays aus dem Plugin. Für Bedrock-Spieler steht an der Mastspitze ein unsichtbarer Rüstungsständer mit dem Item `cyberente:flag_<id>` (Basis-Item `minecraft:paper`); das Attachable zeichnet die Flagge und lässt sie wehen. Quelle ist `scripts/flags.json`, eine Kopie von `src/main/resources/flags.json` aus dem Plugin. Nach Änderungen dort kopieren und neu erzeugen:

```sh
pnpm generate:flags && pnpm format
```

Eigene Flaggen aus der `flags.json` im Plugin-Ordner des Servers sind nicht im Pack und auf Bedrock nicht sichtbar.

### 📥 Download (Java Edition)

[CyberEnte-ResourcePack.zip herunterladen](https://github.com/keksgauner/minecraft-cyberente-resource-pack/releases/latest/download/CyberEnte-ResourcePack-Java.zip) \
`https://github.com/keksgauner/minecraft-cyberente-resource-pack/releases/latest/download/CyberEnte-ResourcePack-Java.zip`

### 📂 Installation (Java Edition)

1. Datei **nicht entpacken**
2. In den Resourcenpack-Ordner im Minecraft-Verzeichnis verschieben \
   Der Standardpfad ist `%appdata%\.minecraft\resourcepacks`
3. In Minecraft unter **Optionen → Ressourcenpakete** aktivieren ✅

### ⚠️ Hinweis

Dieses Resource-Pack wurde speziell für die Nutzung auf dem CyberEnte-Server entwickelt. Es könnte auf anderen Servern nicht ordnungsgemäß funktionieren. Bedrock-Spieler bekommen das Pack automatisch beim Betreten des Servers.
