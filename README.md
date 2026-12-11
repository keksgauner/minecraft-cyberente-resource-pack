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

### 📥 Download (Java Edition)

[CyberEnte-ResourcePack.zip herunterladen](https://github.com/keksgauner/minecraft-cyberente-resource-pack/releases/latest/download/CyberEnte-ResourcePack-Java.zip) \
`https://github.com/keksgauner/minecraft-cyberente-resource-pack/releases/latest/download/CyberEnte-ResourcePack-Java.zip`

### 📂 Installation (Java Edition)

1. Datei **nicht entpacken**
2. In den Resourcenpack-Ordner im Minecraft-Verzeichnis verschieben \
   Der Standardpfad ist `%appdata%\.minecraft\resourcepacks`
3. In Minecraft unter **Optionen → Ressourcenpakete** aktivieren ✅

---

## 🧹 Formatieren & Prüfen

Voraussetzung: Node >= 22.11 und pnpm (`pnpm install`).

- `pnpm run format` formatiert mit Prettier (4 Leerzeichen, LF), `pnpm run format:check` prüft nur.
- `pnpm test` führt alle Prüfungen aus:
    - `validate:json` – Items, Modelle und Geyser-Mappings gegen die Schemas in `schemas/` (`scripts/validate-json.mjs`)
    - `check:pack` – Version in `package.json` = `bedrock/manifest.json`, Texturen, Eltern-Modelle und Item-Modelle
      existieren (`scripts/check-pack.mjs`; Flaggen-Modelle erzeugt das Plugin zur Laufzeit)
    - `test:glyphs` – Glyphen Java/Bedrock (`scripts/test_glyphs.py`)

---

## 👥 Autoren

- 🐤 [@CyberEnte](https://www.github.com/cyberente)
- 🍪 [@KeksGauner](https://www.github.com/keksgauner)

---

### ⚠️ Hinweis

Dieses Resource-Pack wurde speziell für die Nutzung auf dem CyberEnte-Server entwickelt. Es könnte auf anderen Servern nicht ordnungsgemäß funktionieren. Bedrock-Spieler bekommen das Pack automatisch beim Betreten des Servers.
