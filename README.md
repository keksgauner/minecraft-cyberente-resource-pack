# 🦆 CyberEnte-Resource-Pack - Server-Resource-Pack

[![Release](https://img.shields.io/github/v/release/keksgauner/minecraft-cyberente-resource-pack?label=Release&style=for-the-badge)](https://github.com/keksgauner/minecraft-cyberente-resource-pack/releases)
[![License](https://img.shields.io/github/license/keksgauner/minecraft-cyberente-resource-pack?style=for-the-badge)](https://github.com/keksgauner/minecraft-cyberente-resource-pack/blob/master/LICENSE)

> 🛠️ Das **CyberEnte-Resource-Pack**!
> 🍞 Dieses Pack wurde für den privaten CyberEnte-Server entwickelt. Dieses Pack wurde exklusiv für den CyberEnte-Server entwickelt, um euer Spielerlebnis auf ein völlig neues Level zu heben.

---

## 📂 Ordnerstruktur

- 📁 **`bedrock/`** – Texturenpack für **Minecraft Bedrock Edition**
- 📁 **`geysermc/`** – Mappings und Anpassungen für **GeyserMC**
- 📁 **`images/`** – Sonstige Bilder und Vorschau-Screenshots
- 📁 **`java/`** – Texturenpack für **Minecraft Java Edition**

---

## 🔣 Glyphen (eigene Schriftzeichen)

Glyphen sind kleine Bilder, die wie Buchstaben im Chat, in der Tab-Liste, auf Schildern oder im Scoreboard erscheinen (Rang-Tags, Icons, Logos). Aufbau wie im EnderNation-Pack:

- **Java:** `java/assets/minecraft/font/default.json` ordnet einem Zeichen aus dem Bereich `U+E200`–`U+E2FF` ein Bild zu. Die Bilder liegen unter `java/assets/cyberente/textures/font/`.
- **Bedrock:** `scripts/generate_glyph_e2.py` setzt alle Bilder in die Glyph-Seite `bedrock/font/glyph_E2.png` (16 × 16 Zellen à 160 px, Zelle = letzte zwei Hex-Stellen des Zeichens).
- **Vorlage:** `U+E200` ist ein Test-Tag (`font/test/test_tag.png`, „TEST“). Zum Ausprobieren im Spiel z. B. `/tellraw @s {"text":" Hallo","color":"white"}` – weiße Schrift, sonst wird das Bild eingefärbt.

Neue Glyphe hinzufügen:

1. Bild nach `java/assets/cyberente/textures/font/<ordner>/<name>.png` legen.
2. In `default.json` einen `bitmap`-Provider mit `file`, `ascent`, `height` und dem nächsten freien Zeichen in `chars` eintragen (mehrere Zeichen pro Bild: eine Zeichenkette pro Bildzeile).
3. `pnpm run generate:glyphs` (braucht ImageMagick 6 oder 7), danach `pnpm test`.

`pnpm run test:glyphs` prüft, ob Bilder existieren, kein Zeichen doppelt vergeben ist und `glyph_E2.png` zu `default.json` passt (vergessenes Neu-Erzeugen fällt so in der CI auf).

---

### 📥 Download (Java Edition)

[CyberEnte-ResourcePack.zip herunterladen](https://github.com/keksgauner/minecraft-cyberente-resource-pack/releases/latest/download/CyberEnte-ResourcePack-Java.zip) \
`https://github.com/keksgauner/minecraft-cyberente-resource-pack/releases/latest/download/CyberEnte-ResourcePack-Java.zip`

### 📂 Installation (Java Edition)

1. Datei **nicht entpacken**
2. In den Resourcenpack-Ordner im Minecraft-Verzeichnis verschieben \
   Der Standardpfad ist `%appdata%\.minecraft\resourcepacks`
3. In Minecraft unter **Optionen → Ressourcenpakete** aktivieren ✅

---

## 👥 Autoren

- 🐤 [@CyberEnte](https://www.github.com/cyberente)
- 🍪 [@KeksGauner](https://www.github.com/keksgauner)

---

### ⚠️ Hinweis

Dieses Resource-Pack wurde speziell für die Nutzung auf dem CyberEnte-Server entwickelt. Es könnte auf anderen Servern nicht ordnungsgemäß funktionieren. Bedrock-Spieler bekommen das Pack automatisch beim Betreten des Servers.
