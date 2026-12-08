# Adapting this patch to another language

The patch is a **locale pack**, not a French-only hack. Replacing `fr` with another language
code is mechanical; the tooling around it is French-keyed and needs a rename (listed at the end).

> Anchors current as of **4.0.50**. On 4.0.14 the web UI was wired in three more files
> (`useSettingsForm.ts`, `useDragSort.ts`, `GeneralSection.tsx`): upstream now derives them from
> `src/i18n/languages.ts`.

## What the patch does

| Step | File | Effect |
|---|---|---|
| 1. dictionary | `src/i18n/locales/<code>.json` | key/value strings |
| 2. language registry | `src/i18n/languages.ts` | `<code>` entry: drives the selector, the settings form and the fallback |
| 3. registration | `src/i18n/index.ts` | import, `resources`, navigator mapping |
| 4. type | `src/types.ts` | `Language` union |
| 5. Rust settings | `src-tauri/src/settings.rs` | `LANGUAGES` constant: otherwise `<code>` is wiped on save |
| 6. tray menu | `src-tauri/src/tray.rs` | `TrayTexts` `<code>` arm + `<code>*` locale routing |
| 7. quick panel | `src-tauri/src/tray_panel.rs` | `PanelTexts` `<code>` arm |
| 8. tests | `tests/config/languages.json` | shared front/backend fixture |
| 9. macOS | `src-tauri/Info.plist` | `<code>` in `CFBundleLocalizations` |

## Step by step (example: Spanish, `es`)

### 1. Dictionary

Copy `src/i18n/locales/fr.json` to `src/i18n/locales/es.json` and translate the values.
**Keep every `{{placeholder}}`** — i18next substitutes `{{count}}`, `{{app}}`, `{{error}}`…
A lost placeholder breaks the screen.

### 2. The language registry — `src/i18n/languages.ts`

Add the `es` entry to the `LANGUAGES` array (with its label). This registry drives the settings
form and the selector: no need to touch `useSettingsForm.ts` or `GeneralSection.tsx`. Also
check `languageFromLocale`: upstream falls back to `en` for unknown languages — the array entry
is normally enough.

### 3. Register in i18next — `src/i18n/index.ts`

```ts
import es from "./locales/es.json";

const resources = {
  es: { translation: es },
  en: { translation: en },
  /* … the other languages … */
};
```

And the locale loader (`LOCALE_LOADERS`): add `"es"`. Keep `fallbackLng: "en"`: an untranslated
key falls back to English, never to an empty string.

### 4. Types — `src/types.ts`

```ts
language?: "en" | "zh" | "zh-TW" | "de" | "ja" | "ko" | "ru" | "tr" | "es";
```

### 5. Rust settings — `src-tauri/src/settings.rs`

```rust
pub(crate) const LANGUAGES: &[&str] = &["zh", "zh-TW", "en", "de", "ja", "ko", "ru", "tr", "es"];
```

**Mandatory**: `normalize()` filters `language` against this array. Without the `es` entry, the
language is silently wiped every time settings are saved.

### 6. Tray menu — `src-tauri/src/tray.rs`

Two places:

- `map_locale_to_tray_language`: an `else if locale == "es" || locale.starts_with("es-")` branch
  before the `en` fallback;
- `TrayTexts::from_language`: a full `"es" => Self { … }` arm (~65 strings).

### 7. Quick panel — `src-tauri/src/tray_panel.rs`

`PanelTexts::from_language`: an `"es" => Self { … }` arm (17 strings). **Pitfall**: this is a
`match` distinct from the tray menu's — miss one and the panel stays in the fallback language
(Chinese) while everything else is translated.

### 8. Test fixture — `tests/config/languages.json`

The `languages_match_shared_fixture` test compares the TypeScript registry and the Rust constant
against this file. Add `"es"` to the list, `"es": "es"` and any regional mapping
(`"es-MX": "es"`). Otherwise `cargo test` fails.

### 9. macOS — `src-tauri/Info.plist`

Add `<string>es</string>` to the `CFBundleLocalizations` array.

## The tooling is French-keyed

These do not follow the locale code automatically:

| File | What to change |
|---|---|
| `outils/Maj-CC-Switch-FR.ps1` | `$FrFile` path, `fr.json` argument, default language `fr`, script name in the `.bat` |
| `outils/prep_sources.py` | locale code, lexicon table, semantic rules |
| `outils/fill_fr_gaps.py` | `--fr` argument, target file |
| `Mettre-a-jour-CC-Switch-FR.bat` | script name it calls |
| `Appliquer-CC-Switch-FR.bat` | the `language='fr'` write into `settings.json` |
| release naming | `v<version>-fr.N` → `v<version>-es.N` |

Renaming is enough; there is no hidden registry.

## Testing a new language

1. `pnpm install && pnpm tauri build` in the upstream tree with your locale added.
2. Launch, then check: Settings → Language lists your language, the interface switches, no key
   appears raw, no string is empty.
3. **Check the notification-area menu AND the quick panel**: two distinct Rust `match`es — that
   is where a forgotten language hides.
4. Look for truncated labels on buttons and in tables — that is where long translations break.
5. Verify the sorting of a list with accented names.

## Keeping several languages

`fr.json` and `es.json` can coexist: register both in `resources`, add both entries to the
`LANGUAGES` registry (TypeScript **and** Rust) and to both tray `match`es. The default language
is a single constant; the fallback stays `en`.
