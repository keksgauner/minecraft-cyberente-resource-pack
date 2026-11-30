# 🦆 CyberEnte Resource Pack

[![Release](https://img.shields.io/github/v/release/keksgauner/minecraft-cyberente-resource-pack?label=Release&style=for-the-badge)](https://github.com/keksgauner/minecraft-cyberente-resource-pack/releases)
[![License](https://img.shields.io/github/license/keksgauner/minecraft-cyberente-resource-pack?style=for-the-badge)](https://github.com/keksgauner/minecraft-cyberente-resource-pack/blob/main/LICENSE)

> 🛠️ Ein maßgeschneidertes **Minecraft Texturen-Pack** für den privaten CyberEnte-Server – für **Java** und **Bedrock** (über GeyserMC).

---

## 👥 Autoren

- 🐤 [@CyberEnte](https://www.github.com/cyberente)
- 🍪 [@KeksGauner](https://www.github.com/keksgauner)

---

## 📂 Ordnerstruktur

- 📁 **`bedrock/`** – Texturenpack für **Minecraft Bedrock Edition**
- 📁 **`geysermc/`** – Item-Mappings (Format v2) für **GeyserMC**
- 📁 **`images/`** – Sonstige Bilder und Vorschau-Screenshots
- 📁 **`java/`** – Texturenpack für **Minecraft Java Edition** (1.21.4 bis 26.3)
- 📁 **`schemas/`** – JSON-Schemas zur Validierung von Items, Modellen und Mappings

---

### 📥 Download (Java Edition)

[CyberEnte-ResourcePack-Java.zip herunterladen](https://github.com/keksgauner/minecraft-cyberente-resource-pack/releases/latest/download/CyberEnte-ResourcePack-Java.zip) \
`https://github.com/keksgauner/minecraft-cyberente-resource-pack/releases/latest/download/CyberEnte-ResourcePack-Java.zip`

### 📂 Installation (Java Edition)

1. Datei **nicht entpacken**
2. In den Resourcenpack-Ordner im Minecraft-Verzeichnis verschieben \
   Der Standardpfad ist `%appdata%\.minecraft\resourcepacks`
3. In Minecraft unter **Optionen → Ressourcenpakete** aktivieren ✅

### 📱 Bedrock Edition (GeyserMC)

- [`CyberEnte-ResourcePack-Bedrock.mcpack`](https://github.com/keksgauner/minecraft-cyberente-resource-pack/releases/latest/download/CyberEnte-ResourcePack-Bedrock.mcpack) in den `packs`-Ordner von Geyser legen
- [`geyser_mappings.json`](https://github.com/keksgauner/minecraft-cyberente-resource-pack/releases/latest/download/geyser_mappings.json) in den `custom_mappings`-Ordner von Geyser legen
- Benötigt eine Geyser-Version mit Unterstützung für Custom Items **v2** und `gameplay.enable-custom-content: true`
- Die Items werden über die Item-Komponente `item_model` erkannt (z. B. `cyberente:half_bread`)

---

## 🧑‍💻 Entwicklung

```bash
pnpm install
pnpm test           # JSON-Validierung (Geyser-Mappings, Item-Definitions, Modelle)
pnpm run format     # Formatierung mit Prettier
```

### 🚀 Release erstellen

1. Version in `package.json` und `bedrock/manifest.json` anheben
2. Tag pushen, z. B. `git tag v2.0.0 && git push origin v2.0.0` \
   Der Tag muss genau zur Version passen (`v` davor ist optional), sonst bricht der Release ab
3. GitHub Actions baut Java-`.zip`, Bedrock-`.mcpack` und hängt die `geyser_mappings.json` an den Release (inkl. SHA-1)
