#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Applique la francisation de CC Switch a une arborescence de sources.

Strategie en trois etages, du plus sur au plus souple :

  1. on tente d'appliquer le correctif enregistre (git apply) ;
  2. s'il est refuse, on applique des regles semantiques (ancres de code) ;
  3. les fichiers de traduction sont traites a part (copie de fr.json +
     ajout de l'entree "Francais" dans le selecteur de langue des autres
     langues), pour ne jamais ecraser les traductions ameliorées en amont.

Portage 4.0.48 (refonte i18n amont) :
  - la liste des langues vit desormais dans src/i18n/languages.ts (LANGUAGES),
    partagee avec le backend (src-tauri/src/settings.rs LANGUAGES) via la
    fixture generee tests/config/languages.json ;
  - src/i18n/index.ts charge les locales en lazy (LOCALE_LOADERS) ;
  - GeneralSection.tsx, useSettingsForm.ts et useDragSort.ts derivent de
    languages.ts : plus aucune modification a leur apporter ;
  - le menu du tray est traduit (bras "fr" dans TrayTexts + routage des
    locales fr* dans map_locale_to_tray_language) ;
  - Info.plist declare fr (menus contextuels macOS).

Usage :
  python prep_sources.py --tree <dossier_sources> --patch <cc-switch-fr.patch>
                         --fr <fr.json> [--report <rapport.json>]

Code de sortie : 0 = OK, 3 = echec (la compilation ne doit pas etre lancee).
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

# --------------------------------------------------------------------------
# utilitaires
# --------------------------------------------------------------------------

def read_text(path):
    with open(path, "r", encoding="utf-8", newline="") as fh:
        return fh.read()


def write_text(path, text):
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def git(tree, *args):
    return subprocess.run(
        ["git", "-C", tree] + list(args),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def split_patch(text):
    """Decoupe un diff git en blocs (chemin, contenu du bloc)."""
    blocks = []
    for part in re.split(r"(?m)^diff --git ", text)[1:]:
        match = re.match(r"a/(\S+) b/(\S+)", part)
        if match:
            blocks.append((match.group(2), "diff --git " + part))
    return blocks


# --------------------------------------------------------------------------
# regles semantiques : un fichier = une fonction
# --------------------------------------------------------------------------

def sem_languages_ts(text):
    """src/i18n/languages.ts : LANGUAGES est la source unique des langues."""
    if '"fr"' in text and "languageOptionFrench" in text:
        return text
    match = re.search(
        r'(?m)^([ \t]*)\{ id: "en", labelKey: "settings\.languageOptionEnglish", locale: "en-US" \},\s*$',
        text,
    )
    if not match:
        raise RuntimeError('entree "en" introuvable dans LANGUAGES')
    indent = match.group(1)
    line = indent + '{ id: "fr", labelKey: "settings.languageOptionFrench", locale: "fr-FR" },'
    return text[: match.end()] + "\n" + line + text[match.end():]


def sem_i18n_index(text):
    """src/i18n/index.ts : enregistrement de la locale fr."""
    # Architecture 4.0.48+ : chargement paresseux via LOCALE_LOADERS.
    if "LOCALE_LOADERS" in text:
        if re.search(r'(?m)^\s*fr: \(\) => import\("\./locales/fr\.json"\)', text):
            return text
        match = re.search(
            r'(?m)^([ \t]*)en: \(\) => import\("\./locales/en\.json"\),\s*$',
            text,
        )
        if not match:
            raise RuntimeError('chargeur "en" introuvable dans LOCALE_LOADERS')
        indent = match.group(1)
        line = indent + 'fr: () => import("./locales/fr.json"),'
        return text[: match.end()] + "\n" + line + text[match.end():]

    # Architecture imports statiques + resources (en place depuis la 4.0.14).
    changed = False
    if './locales/fr.json' not in text:
        new, count = re.subn(
            r'(import en from "\./locales/en\.json";\s*\n)',
            r'\1import fr from "./locales/fr.json";\n',
            text,
            count=1,
        )
        if not count:
            raise RuntimeError('ancre "import en" introuvable')
        text, changed = new, True

    match = re.search(r"const DEFAULT_LANGUAGE: Language = \"([^\"]*)\";", text)
    if not match:
        raise RuntimeError('ancre "DEFAULT_LANGUAGE" introuvable')
    if match.group(1) != "fr":
        text = text[: match.start(1)] + "fr" + text[match.end(1):]
        changed = True

    start = text.find("const isLanguage")
    if start < 0:
        raise RuntimeError('ancre "isLanguage" introuvable')
    end = text.find(";", start)
    if end < 0:
        raise RuntimeError("fin de isLanguage introuvable")
    if '"fr"' not in text[start:end]:
        text = text[:end] + ' ||\n  value === "fr"' + text[end:]
        changed = True

    if 'startsWith("fr")' not in text:
        match = re.search(r'(?m)^([ \t]*)if \(navigatorLang\?\.startsWith\("en"\)\) \{', text)
        if match:
            indent = match.group(1)
            insert = (
                '{i}if (navigatorLang?.startsWith("fr")) {{\n'
                '{i}  return "fr";\n'
                "{i}}}\n\n"
            ).format(i=indent)
            text = text[: match.start()] + insert + text[match.start():]
            changed = True
        else:
            match = re.search(r'(?m)^\s*return navigatorLang \? "en" : DEFAULT_LANGUAGE;', text)
            if not match:
                raise RuntimeError("ancre de detection de langue systeme introuvable")
            insert = '  if (navigatorLang?.startsWith("fr")) {\n    return "fr";\n  }\n\n'
            text = text[: match.start()] + insert + text[match.start():]
            changed = True

    fallback = 'return navigatorLang ? "en" : DEFAULT_LANGUAGE;'
    if fallback in text:
        text = text.replace(fallback, "return DEFAULT_LANGUAGE;")
        changed = True

    if not re.search(r"(?m)^\s*fr:\s*\{", text):
        match = re.search(r"const resources = \{\n", text)
        if not match:
            raise RuntimeError('ancre "const resources" introuvable')
        text = text[: match.end()] + "  fr: {\n    translation: fr,\n  },\n" + text[match.end():]
        changed = True

    if "applyHtmlLang" not in text:
        hook = (
            "// Keep <html lang> in sync so spell-checking, hyphenation and screen readers\n"
            "// follow the selected interface language.\n"
            "if (typeof document !== \"undefined\") {\n"
            "  const applyHtmlLang = (lng: string) => {\n"
            "    document.documentElement.lang = lng === \"zh\" ? \"zh-CN\" : lng;\n"
            "  };\n"
            "  applyHtmlLang(i18n.language);\n"
            "  i18n.on(\"languageChanged\", applyHtmlLang);\n"
            "}\n\n"
        )
        match = re.search(r"(?m)^export default i18n;\s*$", text)
        if match:
            text = text[: match.start()] + hook + text[match.start():]
        else:
            text = text.rstrip("\n") + "\n\n" + hook
        changed = True

    return text


def sem_settings_form(text):
    """src/hooks/useSettingsForm.ts : derive de languages.ts depuis 4.0.48."""
    if '@/i18n/languages"' in text or 'from "./languages"' in text:
        return text  # rien a faire : le type et la normalisation sont partages

    match = re.search(r"type Language = ([^;]+);", text)
    if not match:
        raise RuntimeError('ancre "type Language" introuvable')
    if '"fr"' not in match.group(1):
        text = text[: match.end(1)] + ' | "fr"' + text[match.end(1):]

    new, count = re.subn(r'if \(!lang\) return "zh";', 'if (!lang) return "fr";', text)
    if count:
        text = new

    if 'normalized === "fr"' not in text:
        edits = []
        for match in re.finditer(r'normalized === "tr"', text):
            window = text[max(0, match.start() - 300): match.end() + 300]
            if '"fr"' in window:
                continue
            tail = text[match.end(): match.end() + 40]
            stripped = tail.lstrip()
            if stripped.startswith("||"):
                position = match.end() + (len(tail) - len(stripped)) + 2
                edits.append((position, '\n    normalized === "fr" ||'))
            elif stripped.startswith(")"):
                edits.append((match.end(), ' ||\n    normalized === "fr"'))
        if not edits:
            raise RuntimeError("aucun test de langue a completer")
        for position, snippet in reversed(edits):
            text = text[:position] + snippet + text[position:]

    index = text.rfind('return "zh";')
    if index >= 0:
        text = text[:index] + 'return "fr";' + text[index + len('return "zh";'):]

    return text


def sem_types(text):
    match = re.search(r"language\?: ([^;]+);", text)
    if not match:
        raise RuntimeError('champ "language?" introuvable')
    if '"fr"' in match.group(1):
        return text
    return text[: match.end(1)] + ' | "fr"' + text[match.end(1):]


def sem_general_section(text):
    """Le selecteur de langue derive de LANGUAGES depuis 4.0.48 : no-op."""
    if "LANGUAGES" in text:
        return text
    if "languageOptionFrench" in text:
        return text
    match = re.search(
        r'(?m)^([ \t]*)\{ value: "tr", labelKey: "settings\.languageOptionTurkish" \},\s*$',
        text,
    )
    if not match:
        match = re.search(
            r'(?m)^([ \t]*)\{ value: "en", labelKey: "settings\.languageOptionEnglish" \},\s*$',
            text,
        )
    if not match:
        raise RuntimeError("liste des langues introuvable dans GeneralSection")
    indent = match.group(1)
    line = indent + '{ value: "fr", labelKey: "settings.languageOptionFrench" },'
    return text[: match.end()] + "\n" + line + text[match.end():]


def sem_drag_sort(text):
    """Le tri localise vit ailleurs depuis 4.0.48 : no-op si l'ancre a bouge."""
    if "fr-FR" in text:
        return text
    match = re.search(r':\s*"en-US";', text)
    if not match:
        return text  # plus de collator local : rien a faire
    replacement = ': i18n.language === "fr" ? "fr-FR" : "en-US";'
    return text[: match.start()] + replacement + text[match.end():]


def sem_settings_rs(text):
    """src-tauri/src/settings.rs : LANGUAGES doit accepter "fr", sinon
    normalize() efface settings.language = "fr" a chaque sauvegarde."""
    match = re.search(r'const LANGUAGES: &\[&str\] = &\[([^\]]*)\];', text)
    if not match:
        raise RuntimeError("constante LANGUAGES introuvable dans settings.rs")
    if '"fr"' in match.group(1):
        return text
    items = [item.strip() for item in match.group(1).split(",") if item.strip()]
    try:
        position = items.index('"en"') + 1
    except ValueError:
        position = len(items)
    items.insert(position, '"fr"')
    replacement = 'const LANGUAGES: &[&str] = &[%s];' % ", ".join(items)
    return text[: match.start()] + replacement + text[match.end():]


TRAY_FR_FIELDS = [
    ("show_main", "Ouvrir CC Switch"),
    ("open_website", "Ouvrir le site officiel"),
    ("lightweight_mode", "Mode léger"),
    ("quit", "Quitter CC Switch"),
    ("quit_stops_routing", "Quitter CC Switch (arrête le service de routage)"),
    ("install_update", "Redémarrer pour mettre à jour vers v{version}"),
    ("projects_label", "Projets"),
    ("no_project_label", "Aucun projet"),
    ("header_direct", "Direct"),
    ("header_route", "Routage"),
    ("header_failover", "Routage · Bascule active"),
    ("header_stack", "Agrégation · Fournisseur par défaut"),
    ("header_stack_default", "Agrégation · Par défaut : {name}"),
    ("failover_note", "Choisi automatiquement dans la file ; modifiable sur la page de l'appli"),
    ("mode_route", "Routage"),
    ("mode_stack", "Agrégation"),
    ("needs_routing_suffix", " (routage requis)…"),
    ("official_blocked_suffix", " (les offres officielles ne passent pas par le routage)"),
    ("direct_only_suffix", " (connexion directe uniquement)"),
    ("open_app_page", "Ouvrir la page {app}"),
    ("add_provider", "Ajouter un fournisseur…"),
    ("almost_out", "presque épuisé"),
    ("needs_attention", "attention requise"),
    ("problem_service_down", "Le service de routage n'est pas lancé (port {port})"),
    ("problem_attach_failed", "{app} : {mode} n'a pas pu se reconnecter au démarrage ; retour en direct"),
    ("problem_switch_failed", "{app} n'a pas basculé : {reason}"),
    ("problem_more", "{count} autres problèmes — ouvrez CC Switch pour les voir"),
    ("tooltip_problem", "CC Switch · Attention requise : {problem}"),
    ("feedback_switched", "{app} a basculé vers {name}. Redémarrez {app} pour appliquer"),
    ("feedback_stack_default", "Le fournisseur par défaut de {app} est désormais {name}. Redémarrez {app} pour appliquer"),
    ("feedback_profile", "Projet « {name} » appliqué à {app}"),
    ("feedback_added", "{name} ajouté à {app}"),
    ("header_additive", "Cliquez pour l'ajouter à la configuration"),
    ("additive_unavailable", "Impossible de lire le fichier de configuration"),
    ("added_count", "{count} ajouté(s)"),
    ("added_label", "Ajouté"),
    ("tier_five_hour", "5 heures"),
    ("tier_weekly", "Hebdomadaire"),
    ("tier_fable", "Fable"),
    ("tier_monthly", "Mensuel"),
    ("tier_kimi_monthly_total", "Total mensuel"),
    ("tier_kimi_monthly_code", "Code mensuel"),
    ("tier_thirty_day", "30 jours"),
    ("tier_credits", "Crédits"),
    ("tier_gemini_pro", "Pro"),
    ("tier_gemini_flash", "Flash"),
    ("tier_gemini_flash_lite", "Flash Lite"),
    ("tier_premium", "Crédits"),
    ("tier_agy_gemini_five_hour", "Gemini 5 heures"),
    ("tier_agy_gemini_weekly", "Gemini hebdomadaire"),
    ("tier_agy_third_party_five_hour", "Claude 5 heures"),
    ("tier_agy_third_party_weekly", "Claude hebdomadaire"),
    ("tier_agy_argon_weekly", "Argon hebdomadaire"),
    ("tier_left", "{label} : {value}% restant"),
    ("tier_used", "{label} : {value}% utilisé"),
    ("tier_used_up", "{label} épuisé"),
    ("balance", "Solde {value}"),
    ("plan_expired", "Offre expirée"),
    ("used_amount", "Utilisé {value}"),
    ("quota_failed", "Quota indisponible"),
    ("quota_failed_login_expired", "Quota indisponible : connexion expirée"),
    ("quota_failed_token_refresh_pending", "Quota indisponible : rafraîchissement du jeton en attente"),
    ("reset_on_date", "Quota {label} réinitialisé le {when}"),
    ("reset_at_time", "Quota {label} réinitialisé à {when}"),
    ("date_format", "%-d %b"),
    ("quota_used", "false"),
]


def sem_tray_rs(text):
    """src-tauri/src/tray.rs : bras "fr" de TrayTexts + routage des locales fr*."""
    changed = False

    # 1. routage de la langue du tray : branches fr* avant le repli en
    if 'locale == "fr"' not in text:
        match = re.search(
            r'(?m)^(?P<i>\s*)\} else if locale == "de" \|\| locale\.starts_with\("de-"\) \{'
            r'(?P<mid>\s*"de"\s*\n)(?P<close>\s*\})',
            text,
        )
        if not match:
            raise RuntimeError('branche "de" de map_locale_to_tray_language introuvable')
        insert = (
            '{i}}} else if locale == "fr" || locale.starts_with("fr-") {{\n'
            '{i}    "fr"\n'
        ).format(i=match.group("i"))
        position = match.start("close")
        text = text[:position] + insert + text[position:]
        changed = True

    # 2. bras de traduction TrayTexts "fr", insere avant le bras "ko"
    if re.search(r'(?m)^\s*"fr" => Self \{', text):
        return text if not changed else text

    match = re.search(r'(?m)^(\s*)"ko" => Self \{\s*$', text)
    if not match:
        raise RuntimeError('bras "ko" de TrayTexts introuvable (point d\'insertion)')
    indent = match.group(1)
    lines = ['%s"fr" => Self {' % indent]
    for field, value in TRAY_FR_FIELDS:
        if field == "quota_used":
            lines.append("%s    quota_used: false," % indent)
        elif field == "date_format":
            lines.append('%s    date_format: "%s",' % (indent, value))
        else:
            escaped = value.replace("\\", "\\\\").replace('"', '\\"')
            lines.append('%s    %s: "%s",' % (indent, field, escaped))
    lines.append("%s}," % indent)
    block = "\n".join(lines) + "\n"
    text = text[: match.start()] + block + text[match.start():]
    return text


PANEL_FR_FIELDS = [
    ("switch_provider", "Changer de fournisseur"),
    ("search_placeholder", "Rechercher des fournisseurs…"),
    ("in_use", "Utilisé"),
    ("no_match", "Aucun fournisseur correspondant"),
    ("open_main", "Ouvrir la fenêtre principale"),
    ("quit", "Quitter"),
    ("settings", "Paramètres"),
    ("lightweight_mode", "Mode léger"),
    ("open_panel", "Ouvrir le panneau rapide"),
    ("config_tab", "Configuration"),
    ("usage_tab", "Utilisation"),
    ("resets_in", "Réinitialisation dans {when}"),
    ("duration_days", "{n} j"),
    ("duration_hours", "{n} h"),
    ("duration_minutes", "{n} min"),
    ("duration_sep", " "),
    ("reset_credits", "{count} réinitialisations disponibles"),
]


def sem_tray_panel_rs(text):
    """src-tauri/src/tray_panel.rs : bras "fr" de PanelTexts (textes du panneau
    rapide de la barre des taches). Match distinct de TrayTexts : sans lui le
    panneau retombe sur le repli chinois quand settings.language = fr."""
    if re.search(r'(?m)^\s*"fr" => Self \{', text):
        return text
    match = re.search(r'(?m)^(\s*)"tr" => Self \{\s*$', text)
    if not match:
        raise RuntimeError('bras "tr" de PanelTexts introuvable (point d\'insertion)')
    indent = match.group(1)
    lines = ['%s"fr" => Self {' % indent]
    for field, value in PANEL_FR_FIELDS:
        escaped = value.replace("\\", "\\\\").replace('"', '\\"')
        lines.append('%s    %s: "%s",' % (indent, field, escaped))
    lines.append("%s}," % indent)
    block = "\n".join(lines) + "\n"
    return text[: match.start()] + block + text[match.start():]


def sem_languages_fixture(text):
    """tests/config/languages.json : fixture partagee front/backend."""
    data = json.loads(text)
    changed = False

    languages = data.get("languages")
    if isinstance(languages, list) and "fr" not in languages:
        try:
            position = languages.index("en") + 1
        except ValueError:
            position = len(languages)
        languages.insert(position, "fr")
        changed = True

    mapping = data.get("localeToLanguage")
    if isinstance(mapping, dict):
        for locale, language in (("fr", "fr"), ("fr-FR", "fr")):
            if mapping.get(locale) != language:
                mapping[locale] = language
                changed = True

    if not changed:
        return text
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def sem_info_plist(text):
    """src-tauri/Info.plist : declarer fr dans CFBundleLocalizations."""
    if re.search(r"<string>fr</string>", text) and "fr" in (
        re.findall(r"<string>([^<]+)</string>", text)
    ):
        # fr deja declare quelque part : verifier qu'il est dans le tableau
        array = re.search(
            r"<key>CFBundleLocalizations</key>\s*<array>([\s\S]*?)</array>", text
        )
        if array and "<string>fr</string>" in array.group(1):
            return text
    match = re.search(
        r"(<key>CFBundleLocalizations</key>\s*<array>\s*\n)(\s*)<string>en</string>\s*\n",
        text,
    )
    if not match:
        raise RuntimeError("CFBundleLocalizations : entree en introuvable")
    indent = match.group(2)
    line = indent + "<string>fr</string>\n"
    return text[: match.end()] + line + text[match.end():]


SEMANTIC = {
    "src/i18n/languages.ts": sem_languages_ts,
    "src/i18n/index.ts": sem_i18n_index,
    "src/hooks/useSettingsForm.ts": sem_settings_form,
    "src/types.ts": sem_types,
    "src/components/settings/sections/GeneralSection.tsx": sem_general_section,
    "src/hooks/useDragSort.ts": sem_drag_sort,
    "src-tauri/src/settings.rs": sem_settings_rs,
    "src-tauri/src/tray.rs": sem_tray_rs,
    "src-tauri/src/tray_panel.rs": sem_tray_panel_rs,
    "tests/config/languages.json": sem_languages_fixture,
    "src-tauri/Info.plist": sem_info_plist,
}


# --------------------------------------------------------------------------
# fichiers de traduction
# --------------------------------------------------------------------------

LANGUAGE_LABELS = [
    ("en", "Français"),
    ("zh", "法语"),
    ("zh-TW", "法語"),
    ("ja", "フランス語"),
    ("tr", "Fransızca"),
    ("de", "Französisch"),
    ("ko", "프랑스어"),
    ("ru", "Французский"),
]


def add_language_option(path, label):
    """Ajoute settings.languageOptionFrench en conservant la mise en forme."""
    text = read_text(path)
    if "languageOptionFrench" in text:
        return False

    lines = text.splitlines(keepends=True)

    def find(key):
        for position, line in enumerate(lines):
            if re.match(r'^\s*"%s"\s*:' % key, line):
                return position
        return None

    anchor = find("languageOptionTurkish")
    if anchor is None:
        anchor = find("languageOptionEnglish")

    if anchor is not None:
        raw = lines[anchor]
        indent = re.match(r"^(\s*)", raw).group(1)
        stripped = raw.rstrip("\r\n")
        newline = raw[len(stripped):] or "\n"
        if not stripped.rstrip().endswith(","):
            stripped = stripped.rstrip() + ","
        lines[anchor] = stripped + newline

        following = ""
        for candidate in lines[anchor + 1:]:
            if candidate.strip():
                following = candidate
                break
        needs_comma = not following.lstrip().startswith("}")
        entry = '{indent}"languageOptionFrench": "{label}"{comma}'.format(
            indent=indent,
            label=label,
            comma="," if needs_comma else "",
        )
        lines.insert(anchor + 1, entry + newline)
        write_text(path, "".join(lines))
        return True

    # repli : reecriture JSON complete
    data = json.loads(text)
    settings = data.get("settings")
    if not isinstance(settings, dict):
        raise RuntimeError("objet settings absent")
    settings["languageOptionFrench"] = label
    write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return True


# --------------------------------------------------------------------------
# programme principal
# --------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tree", required=True)
    parser.add_argument("--patch", required=True)
    parser.add_argument("--fr", required=True)
    parser.add_argument("--report", default="")
    args = parser.parse_args()

    tree = os.path.abspath(args.tree)
    report = {"files": [], "warnings": [], "errors": [], "locales": []}

    blocks = split_patch(read_text(args.patch))
    code_blocks = [
        item for item in blocks
        if not item[0].replace("\\", "/").startswith("src/i18n/locales/")
    ]

    tmp_patch = os.path.join(tempfile.gettempdir(), "ccswitchfr-%d.patch" % os.getpid())
    try:
        for path, block in code_blocks:
            target = os.path.join(tree, *path.split("/"))
            if not os.path.exists(target):
                report["warnings"].append("fichier absent de la nouvelle version : " + path)
                continue

            write_text(tmp_patch, block)
            applied = False
            for extra in (["--3way"], []):
                check = git(tree, "apply", "--check", *(extra + [tmp_patch]))
                if check.returncode != 0:
                    continue
                result = git(tree, "apply", *(extra + [tmp_patch]))
                if result.returncode == 0:
                    applied = True
                    break

            if applied:
                report["files"].append({"file": path, "method": "patch"})
                continue

            rule = SEMANTIC.get(path)
            if not rule:
                report["errors"].append("correctif refuse et aucune regle pour : " + path)
                continue
            try:
                before = read_text(target)
                after = rule(before)
                if after != before:
                    write_text(target, after)
                report["files"].append({"file": path, "method": "semantique"})
                if after != before:
                    report["warnings"].append("applique par regle semantique (a relire) : " + path)
            except Exception as exc:  # noqa: BLE001
                report["errors"].append("%s : %s" % (path, exc))
    finally:
        try:
            os.remove(tmp_patch)
        except OSError:
            pass

    # --- regles semantiques pour les fichiers absents du correctif ----------
    # (nouvelle architecture amont : languages.ts, backend Rust, fixture, plist)
    patched_paths = {path for path, _ in code_blocks}
    for path, rule in SEMANTIC.items():
        if path in patched_paths:
            continue
        target = os.path.join(tree, *path.split("/"))
        if not os.path.exists(target):
            report["warnings"].append("fichier absent de la nouvelle version : " + path)
            continue
        try:
            before = read_text(target)
            after = rule(before)
            if after != before:
                write_text(target, after)
                report["files"].append({"file": path, "method": "semantique"})
                report["warnings"].append("applique par regle semantique (a relire) : " + path)
            else:
                report["files"].append({"file": path, "method": "deja conforme"})
        except Exception as exc:  # noqa: BLE001
            report["errors"].append("%s : %s" % (path, exc))

    # --- traductions -----------------------------------------------------
    locale_dir = os.path.join(tree, "src", "i18n", "locales")
    if not os.path.isdir(locale_dir):
        report["errors"].append("dossier des traductions introuvable : " + locale_dir)
    else:
        fr_target = os.path.join(locale_dir, "fr.json")
        write_text(fr_target, read_text(args.fr))
        try:
            json.loads(read_text(fr_target))
        except Exception as exc:  # noqa: BLE001
            report["errors"].append("fr.json invalide : %s" % exc)
        report["locales"].append("fr.json (copie)")

        for lang, label in LANGUAGE_LABELS:
            source = os.path.join(locale_dir, lang + ".json")
            if not os.path.exists(source):
                report["warnings"].append("traduction absente en amont : " + lang + ".json")
                continue
            try:
                if add_language_option(source, label):
                    report["locales"].append(lang + ".json (entree Francais)")
            except Exception as exc:  # noqa: BLE001
                report["warnings"].append("%s.json : %s" % (lang, exc))

    # --- controle final ---------------------------------------------------
    index_path = os.path.join(tree, "src", "i18n", "index.ts")
    languages_path = os.path.join(tree, "src", "i18n", "languages.ts")
    if os.path.exists(index_path):
        content = read_text(index_path)
        if "fr.json" not in content:
            report["errors"].append("verification i18n : fr.json absent")
        if "LOCALE_LOADERS" in content:
            if not re.search(r'fr: \(\) => import\("\./locales/fr\.json"\)', content):
                report["errors"].append("verification i18n : chargeur fr absent")
        elif '"fr"' not in content:
            report["errors"].append('verification i18n : "fr" absent')
        if "LOCALE_LOADERS" not in content and "DEFAULT_LANGUAGE" not in content:
            report["errors"].append("verification i18n : DEFAULT_LANGUAGE absent")
    if os.path.exists(languages_path):
        content = read_text(languages_path)
        for needle in ('"fr"', "languageOptionFrench", "DEFAULT_LANGUAGE"):
            if needle not in content:
                report["errors"].append("verification languages.ts : %s absent" % needle)
    settings_rs = os.path.join(tree, "src-tauri", "src", "settings.rs")
    if os.path.exists(settings_rs) and '"fr"' not in read_text(settings_rs):
        report["errors"].append("verification backend : 'fr' absent de settings.rs")

    text_report = json.dumps(report, ensure_ascii=False, indent=2)
    print(text_report)
    if args.report:
        write_text(args.report, text_report + "\n")

    return 3 if report["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
