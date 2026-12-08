**Interface française de CC Switch 4.0.50** — binaire prêt à l'emploi.

## Installation

1. Télécharge `cc-switch.exe` ci-dessous.
2. Place-le dans le dossier `patch\` du dépôt (à côté des `.bat`).
3. Vérifie l'empreinte : `certutil -hashfile cc-switch.exe SHA256` et compare-la à `SHA256SUMS.txt`.
4. Double-clique **`Appliquer-CC-Switch-FR.bat`** : il sauvegarde ton installation actuelle dans
   `old\`, installe le binaire français, passe la langue à `fr` et relance l'application.

Aucun droit administrateur requis. Sans binaire, `Mettre-a-jour-CC-Switch-FR.bat` reconstruit
l'application depuis les sources upstream et la francise.

## Quoi de neuf dans v4.0.50-fr.1

- Traduction portée sur **CC Switch 4.0.50** : 5 007 clés dans `fr.json` (+19).
- **Patch upstream appliqué tel quel** (aucune règle de repli nécessaire) : le câblage `fr`
  de la 4.0.48 reste compatible avec la 4.0.50.
- Nouvelles chaînes : terminaux Linux supplémentaires (Ptyxis, GNOME Console, Terminator,
  WezTerm, Foot), champs de configuration Codex pour l'effort de raisonnement
  (`reasoning_effort`), emplacements de configuration de Claude Desktop et de
  WorkBuddy/CodeBuddy/Qoder/Copilot, alerte Antigravity sur `admin_settings.json`.

## Notes

- Le binaire est compilé depuis le tag `v4.0.50` + le patch de ce dépôt
  (`fichiers-modifies/cc-switch-fr.patch`). Aucune logique métier n'est modifiée.
- En cas de problème : `Restaurer-CC-Switch.bat` remet la version officielle.

---

**French interface for CC Switch 4.0.50** — prebuilt binary.

## Install

1. Download `cc-switch.exe` below.
2. Put it in the repository's `patch\` folder (next to the `.bat` files).
3. Verify the hash: `certutil -hashfile cc-switch.exe SHA256` and compare with `SHA256SUMS.txt`.
4. Double-click **`Appliquer-CC-Switch-FR.bat`**: it backs up your current install into `old\`,
   installs the French binary, sets the language to `fr` and relaunches the app.

No administrator rights required. Without the binary, `Mettre-a-jour-CC-Switch-FR.bat` rebuilds
the app from upstream sources and applies the translation.

## What's new in v4.0.50-fr.1

- Translation ported to **CC Switch 4.0.50**: 5,007 keys in `fr.json` (+19).
- **Upstream patch applied as-is** (no fallback rules needed): the 4.0.48 `fr` wiring is still
  compatible with 4.0.50.
- New strings: additional Linux terminals (Ptyxis, GNOME Console, Terminator, WezTerm, Foot),
  Codex reasoning-effort configuration fields (`reasoning_effort`), config paths for Claude
  Desktop and WorkBuddy/CodeBuddy/Qoder/Copilot, Antigravity `admin_settings.json` warning.
