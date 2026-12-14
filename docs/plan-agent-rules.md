# Plan: Regeln für KI-Agenten

Status: **Plan, noch nicht umgesetzt.** Das Pack ist Submodul von `minecraft-cyberente`
(`other/minecraft-cyberente-resource-pack`). Die allgemeinen Regeln stehen dort (Plan in
`minecraft-cyberente/docs/plan-agent-rules.md`); hier nur der Verweis und die Besonderheiten des Packs.
Vorbild für die Pack-Regeln: EnderNation `docs/agents/conventions-web.md`, Abschnitt Resource-Pack.

## Entscheidungen des Users (2026-12-09)

- Regeln von CyberEnte gelten auch hier: Feature-Branch + PR nach `master`, nie selbst mergen; semantische Commits
  ohne `[AI]`; Commits ohne GPG-Signatur (`--no-gpg-sign`); bei Unklarheiten fragen; keine Releases ohne Ansage.
- **Paketmanager: npm.** `pnpm-lock.yaml` wird gelöscht, `package-lock.json` bleibt.
- **Werkzeuge in Node** wie in EnderNation; Python 3 nur für Bildbearbeitung. Bestehende Python-Skripte beim
  Anfassen umstellen, soweit sie keine Bilder bearbeiten.

## Zielstruktur

| Datei                          | Inhalt                                                                                                                   |
| ------------------------------ | ------------------------------------------------------------------------------------------------------------------------ |
| `AGENTS.md` (neu, Repo-Wurzel) | Verweis auf die Regeln in `minecraft-cyberente` (GitHub-Link, da das Pack einzeln klonbar ist) und die Pack-Regeln unten |
| `CLAUDE.md` (neu, Repo-Wurzel) | Ein Verweis auf `AGENTS.md`                                                                                              |

Die Pack-Regeln sind kurz; eine eigene `docs/agents/` lohnt sich erst, wenn sie wachsen.

## Pack-Regeln (`AGENTS.md`)

- **Releases nur auf Ansage:** Tag `v<version>` löst `release.yaml` aus – ebenso ein Merge auf `master`, dessen
  Version in `package.json` noch keinen Tag hat (dann erstellt der Workflow Tag und Release; Suffix = Pre-Release). Bedrock lädt das Pack nur bei neuer
  Version neu – jede Änderung, die Spieler sehen sollen, braucht eine neue Version.
- **Version synchron** in `package.json` **und** `bedrock/manifest.json` (`header` und alle `modules`);
  `release.yaml` prüft das gegen den Tag.
- **Kopplung mit dem Plugin:** Item-Models, Glyphen und Geyser-Mappings werden im Plugin `minecraft-cyberente`
  benutzt (`setItemModel`, Glyphen). Namen nie ändern oder löschen, ohne die Nutzung im Plugin zu prüfen; gemeinsam
  ausrollen. Glyphen im Plugin als Unicode-Escape.
- **JSON:** Prettier (4 Leerzeichen, LF, `.prettierrc`); je JSON-Art ein Schema in
  `schemas/<art>.schema.json`, geprüft über `validate:*`.
- **Werkzeuge:** neue Werkzeuge in Node als `scripts/<verb>-<ziel>.mjs`, nur mit vorhandenen Abhängigkeiten;
  Python 3 (`python3 -I`) nur für Bildbearbeitung. npm-Skripte `<verb>:<ziel>`; `npm test` = alle Prüfungen.
  Werkzeuge enden bei Fehlern mit Exit ≠ 0 und nennen Datei und Schlüssel.
- **Prüfen vor dem Commit:** `npm ci`, `npm run format:check`, `npm test`.
- **Bedrock und Java** immer beide bedenken (`java/`, `bedrock/`, `geysermc/`); Abnahme auf beiden Clients getrennt
  melden.
- Keine erzeugten Zips committen (`*.zip` ist ignoriert).

## Umsetzungsschritte (nach Freigabe)

1. `pnpm-lock.yaml` löschen; in `package.json` `pnpm run` → `npm run`.
2. `.github/workflows/ci.yaml`: `pnpm/action-setup` entfernen, Cache `npm`, `npm ci`, `npm run format:check`,
   `npm test`.
3. `AGENTS.md` und `CLAUDE.md` anlegen.
4. Skripte: `generate_*.py` und `test_glyphs.py` prüfen – was keine Bilder bearbeitet (z. B. JSON-Erzeugung,
   `test_glyphs.py`), beim nächsten Anfassen nach `scripts/<verb>-<ziel>.mjs` umstellen; Bildteile bleiben Python.
