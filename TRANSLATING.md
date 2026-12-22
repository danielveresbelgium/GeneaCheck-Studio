# Translate GeneaCheck Studio

The reference is [locales/en.json](locales/en.json). Dutch is [locales/nl.json](locales/nl.json). Both are UTF-8 JSON objects. Use Settings → Translation folder to find the writable locales directory beside GeneaCheck.exe. In a source checkout it is beside main.py.

## Create a language

1. Copy en.json to a new filename such as fr.json. Use a lowercase two- or three-letter language code, with optional hyphenated subtags such as pt-br. Use only letters and digits in subtags.
2. Set the metadata to match the filename. Use the native name shown in Settings. Translate the values, leaving keys such as nav.findings and project.new unchanged. This fragment illustrates the format.

```json
{
  "_meta": {"code": "fr", "name": "Français"},
  "project.new": "Nouveau projet",
  "nav.people": "Personnes",
  "backup.count": {"one": "{count} sauvegarde", "other": "{count} sauvegardes"}
}
```

3. Keep placeholders such as {person}, {role}, {0} and {count} exactly, including their number of occurrences. Reordering is allowed. Double literal braces. Preserve leading or trailing spaces, line breaks, formatting tags, keyboard mnemonics and file extensions. Use one for the count 1 and other for every other count. This release supports these two forms. Never include scripts, expressions, format specifiers, links or new markup.
4. Save the file and restart. Choose the native name in Settings → Language. Missing entries or invalid placeholders use English. Invalid JSON, duplicate keys and invalid metadata exclude the whole pack. The bundled reference permits startup even if the external English file is damaged.
5. In a checkout run `python validate_translations.py locales/fr.json` or run without arguments for all languages. Resolve each missing, unused, malformed or duplicate entry. The source scan includes literal keys and legacy reference strings. Run `python -m unittest discover -s tests` with the project dependencies installed.
6. Try an empty project and the example tree. Check long labels, reports, both themes, findings with dates, duplicate evidence, research decisions, backup confirmation and restart. Use fictional data. Keep names, source text, notes and GEDCOM values unchanged.

## Submit through GitHub

Fork [the repository](https://github.com/danielveresbelgium/GeneaCheck-Studio), branch from main, commit your language file and open a pull request. Include the language and region, test results and any terminology questions. Exclude project files, credentials and personal information. A new locale needs no Python changes or rebuild.

Maintainers adding keys update both shipped packs and synchronize app/reference.json from locales/en.json. Preserve app/legacy.json, which records historical identifiers used in databases and validation hashes. Never translate those identifiers.
