# Adapter ce patch à une autre langue

Le patch est un **pack de locale**, pas un bricolage franco-français. Remplacer `fr` par un autre
code de langue est mécanique ; l'outillage autour, lui, est câblé sur le français et demande un
renommage (liste en fin de document).

> Ancres à jour de la **4.0.50**. Sur la 4.0.14, l'interface web se câblait dans trois fichiers
> de plus (`useSettingsForm.ts`, `useDragSort.ts`, `GeneralSection.tsx`) : l'amont les dérive
> désormais de `src/i18n/languages.ts`.

## Ce que fait le patch

| Étape | Fichier | Effet |
|---|---|---|
| 1. dictionnaire | `src/i18n/locales/<code>.json` | les chaînes |
| 2. registre des langues | `src/i18n/languages.ts` | entrée `<code>` : dérive le sélecteur, les réglages et le repli |
| 3. enregistrement | `src/i18n/index.ts` | import, `resources`, détection navigateur |
| 4. type | `src/types.ts` | union `Language` |
| 5. réglages Rust | `src-tauri/src/settings.rs` | constante `LANGUAGES` : sinon `<code>` est effacé à la sauvegarde |
| 6. menu tray | `src-tauri/src/tray.rs` | bras `<code>` de `TrayTexts` + routage des locales `<code>*` |
| 7. panneau rapide | `src-tauri/src/tray_panel.rs` | bras `<code>` de `PanelTexts` |
| 8. tests | `tests/config/languages.json` | fixture partagée front/backend |
| 9. macOS | `src-tauri/Info.plist` | `<code>` dans `CFBundleLocalizations` |

## Pas à pas (exemple : espagnol, `es`)

### 1. Le dictionnaire

Copie `src/i18n/locales/fr.json` en `src/i18n/locales/es.json` et traduis les valeurs.
**Conserve chaque `{{variable}}`** : i18next substitue `{{count}}`, `{{app}}`, `{{error}}`…
Une variable perdue casse l'écran.

### 2. Le registre des langues — `src/i18n/languages.ts`

Ajoute l'entrée `es` au tableau `LANGUAGES` (avec son libellé). C'est ce registre qui pilote le
formulaire de réglages et le sélecteur : pas besoin de toucher à `useSettingsForm.ts` ni à
`GeneralSection.tsx`. Vérifie aussi `languageFromLocale` : l'amont retombe sur `en` pour les
langues qu'il ne connaît pas — l'entrée au tableau suffit normalement.

### 3. Enregistrer dans i18next — `src/i18n/index.ts`

```ts
import es from "./locales/es.json";

const resources = {
  es: { translation: es },
  en: { translation: en },
  /* … les autres langues … */
};
```

Et le chargeur de locale (`LOCALE_LOADERS`) : ajoute `"es"`. Garde `fallbackLng: "en"` : une clé
non traduite retombe sur l'anglais, jamais sur du vide.

### 4. Les types — `src/types.ts`

```ts
language?: "en" | "zh" | "zh-TW" | "de" | "ja" | "ko" | "ru" | "tr" | "es";
```

### 5. Les réglages Rust — `src-tauri/src/settings.rs`

```rust
pub(crate) const LANGUAGES: &[&str] = &["zh", "zh-TW", "en", "de", "ja", "ko", "ru", "tr", "es"];
```

**Obligatoire** : `normalize()` filtre `language` sur ce tableau. Sans l'entrée `es`, la langue
est effacée silencieusement à chaque sauvegarde des réglages.

### 6. Le menu tray — `src-tauri/src/tray.rs`

Deux endroits :

- `map_locale_to_tray_language` : une branche `else if locale == "es" || locale.starts_with("es-")`
  avant le repli `en` ;
- `TrayTexts::from_language` : un bras `"es" => Self { … }` complet (~65 chaînes).

### 7. Le panneau rapide — `src-tauri/src/tray_panel.rs`

`PanelTexts::from_language` : un bras `"es" => Self { … }` (17 chaînes). **Piège** : c'est un
`match` distinct de celui du menu tray — n'en rater qu'un laisse le panneau dans la langue de
repli (le chinois) alors que le reste est traduit.

### 8. La fixture de tests — `tests/config/languages.json`

Le test `languages_match_shared_fixture` compare le registre TypeScript et la constante Rust à
ce fichier. Ajoute `"es"` à la liste, `"es": "es"` et le mappage régional éventuel
(`"es-MX": "es"`). Sinon `cargo test` échoue.

### 9. macOS — `src-tauri/Info.plist`

Ajoute `<string>es</string>` dans le tableau `CFBundleLocalizations`.

## L'outillage, lui, est câblé sur le français

Ces fichiers ne suivent pas le code de langue automatiquement :

| Fichier | Ce qu'il faut changer |
|---|---|
| `outils/Maj-CC-Switch-FR.ps1` | chemin `$FrFile`, argument `fr.json`, langue par défaut `fr`, nom du script appelé |
| `outils/prep_sources.py` | code de langue, table de lexique, règles sémantiques |
| `outils/fill_fr_gaps.py` | argument `--fr`, fichier cible |
| `Mettre-a-jour-CC-Switch-FR.bat` | nom du script appelé |
| `Appliquer-CC-Switch-FR.bat` | l'écriture `language='fr'` dans `settings.json` |
| nommage des releases | `v<version>-fr.N` → `v<version>-es.N` |

Un renommage suffit : il n'y a pas de registre caché.

## Tester une nouvelle langue

1. `pnpm install && pnpm tauri build` dans l'arbre upstream avec ta locale ajoutée.
2. Lance, puis vérifie : Réglages → Langue propose ta langue, l'interface bascule, aucune clé
   brute, aucune chaîne vide.
3. **Vérifie le menu de la zone de notification ET le panneau rapide** : ce sont deux `match`
   Rust distincts, c'est là qu'une langue oubliée se cache.
4. Cherche les libellés tronqués sur les boutons et dans les tableaux — c'est là que les
   traductions longues cassent.
5. Vérifie le tri d'une liste contenant des accents.

## Garder plusieurs langues

`fr.json` et `es.json` peuvent coexister : enregistre les deux dans `resources`, ajoute les deux
entrées au registre `LANGUAGES` (TypeScript **et** Rust) et aux deux `match` du tray. La langue
par défaut reste une seule constante ; le repli reste `en`.
