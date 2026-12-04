# Journal des versions

## v4.0.48-fr.1 — 2026-12-04

**Portage de la traduction sur CC Switch 4.0.48.**

- Traduction reprise sur la 4.0.48 : `fr.json` avec **4 988 clés** (nouveaux textes traduits via
  `fill_fr_gaps.py` + cache, relu à l'écran).
- L'amont a remodelé sa gestion des langues : le sélecteur et les réglages dérivent désormais de
  `src/i18n/languages.ts`. L'entrée `fr` dans ce registre remplace les trois retouches de la
  4.0.14 (`useSettingsForm.ts`, `useDragSort.ts`, `GeneralSection.tsx` — plus nécessaire).
- **Nouveau : le menu de la zone de notification est traduit.** Deux `match` Rust câblent les
  textes natifs : `TrayTexts` (`tray.rs`, menu de l'icône) et `PanelTexts` (`tray_panel.rs`,
  panneau rapide). Chacun reçoit un bras `fr` complet, plus le routage des locales `fr*`.
- `settings.rs` : la normalisation conserve `language: "fr"` (sinon la langue est effacée à
  chaque sauvegarde des réglages).
- `Info.plist` (macOS) et la fixture partagée `tests/config/languages.json` : entrée `fr`.
- `outils/prep_sources.py` : règles sémantiques 4.0.48 (les ancres de la 4.0.14 ont bougé),
  nouvelles règles `tray.rs`, `tray_panel.rs`, `settings.rs`, `languages.ts`, fixture, plist ;
  repli 4.0.14 conservé.
- Binaire : `cc-switch.exe` (58,0 Mo), compilé depuis le tag `v4.0.48` + le patch, vérifié à
  l'écran (fenêtre principale, menu tray, panneau rapide, menus déroulants).
- Correctif en cours de portage : le premier build laissait le panneau rapide en chinois —
  `PanelTexts::from_language` n'avait pas de bras `fr` ; corrigé et documenté dans
  [docs/METHODE.md](docs/METHODE.md) (« piège connu »).
- Journal d'installation : `journaux/install-fr.log`.

## v4.0.14-fr.2 — 2026-10-17 (documentation, binaire inchangé)

- Ajout de **`README.en.md`** : notice anglaise complète, écrite pour un lecteur anglophone
  (installation, reconstruction, restauration, limites, intégrité).
- Le README français renvoie vers la version anglaise et ne duplique plus le résumé.
- Nouvelle section **« Autres langues »** dans les deux README : le mécanisme ajoute une locale,
  il n'est pas lié au français.
- Nouveaux guides : `docs/AUTRES-LANGUES.md` (français) et `docs/OTHER-LANGUAGES.md` (anglais),
  avec les ancres exactes des six fichiers à modifier et la liste de ce qui reste câblé sur `fr`
  dans les scripts et l'outillage.
- **Binaire inchangé** : celui de `v4.0.14-fr.1`, non dupliqué dans cette release.

## v4.0.14-fr.1 — 2026-10-17

**Première publication de la traduction française.**

- Traduction de l'interface de **CC Switch 4.0.14** : `fr.json` avec **4 200 clés**.
- Français par défaut, les six langues d'origine restent disponibles (中文, English, 日本語,
  Türkçe, 繁體中文).
- Six fichiers source modifiés : `i18n/index.ts`, `types.ts`, `useSettingsForm.ts`,
  `useDragSort.ts`, `GeneralSection.tsx`, plus le dictionnaire `fr.json`.
- Lexique harmonisé : « fournisseur », « Session », « Enregistrer », « Effacer »,
  « Minimiser la fenêtre ».
- Scripts : `Appliquer-CC-Switch-FR.bat`, `Mettre-a-jour-CC-Switch-FR.bat`,
  `Restaurer-CC-Switch.bat`.
- Outillage : `Maj-CC-Switch-FR.ps1`, `prep_sources.py`, `fill_fr_gaps.py`,
  `cache-traductions.json`.
- Release : `cc-switch.exe` (41,7 Mo) + `SHA256SUMS.txt`.
- Journaux des mises à jour conservés dans `journaux/`, chemins personnels remplacés par
  `<utilisateur>`.

### Vérifications effectuées (reprises de la notice d'origine)

- Mise à jour officielle 4.0.12 → 4.0.14 appliquée et vérifiée.
- Patch français appliqué sur la 4.0.14, interface contrôlée : langue `fr`, menus et pages en
  français.
- Script de mise à jour testé de bout en bout : téléchargement, francisation, compilation,
  installation, relance — interface française au redémarrage.
