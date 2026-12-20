# Arbeitsweise

Das Pack ist Submodul von [minecraft-cyberente](https://github.com/keksgauner/minecraft-cyberente)
(`other/minecraft-cyberente-resource-pack`). Die allgemeinen Regeln stehen dort in `docs/next-steps.md`,
Abschnitt „Arbeitsweise im Repo“. Hier nur das, was das Pack betrifft.

- **Branch:** Arbeit direkt auf `master`.
- **Releases nur auf Wunsch:** Ein Push auf `master` mit einer Version ohne Tag erstellt Tag und Release
  (`release.yaml`). Bedrock lädt das Pack nur bei neuer Version neu.
- **Version gleich** in `package.json` und `bedrock/manifest.json` (`header` und alle `modules`).
- **Kopplung mit dem Plugin:** Item-Models, Glyphen, Sounds und Geyser-Mappings nutzt das Plugin. Namen nur
  ändern, wenn das Plugin mitzieht. `scripts/car_models.json` ist eine Kopie von `car-models.json` aus dem Plugin.
- **Java und Bedrock** immer beide bedenken (`java/`, `bedrock/`, `geysermc/`).
- **Prüfen vor dem Commit:** `pnpm install`, `pnpm run format:check`, `pnpm test`.
