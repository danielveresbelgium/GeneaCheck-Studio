# Commands

Use `geneacheck-cli [--lang en|nl] [--format text|json] [--local-full] --project FILE.gcs GROUP VERB [arguments]`. Global options may follow the verb. Omit the project for --version, --help and capabilities. Append --help to any group or verb. Defaults are English and text. Use double quotes around GEDCOM identifiers including both @ characters. PID means person, FID family, SID source, DID discovery and BID managed backup.

| Group | Verbs and arguments |
|---|---|
| project | info, stats, revision, integrity, create --name NAME |
| person | list, search [NAME] [--fuzzy SCORE], show PID, events PID, relatives PID, duplicates PID |
| family | list, show FID, parents PID, spouses PID, children PID, siblings PID, ancestors PID [--depth N], descendants PID [--depth N] |
| source | list, search [TITLE], show SID, citations SID, evidence PID-or-FID |
| validate | project, person PID, family FID, duplicates [--id PID] |
| research | context PID --objective TEXT [--depth N], objectives PID, history PID, missing PID, submit --file FILE.json-or-dash [--dry-run] |
| discovery | list, show DID, evidence DID, preview DID, status DID |
| backup | list, verify BID, create |
| export | gedcom --output NEW.ged, json --output NEW.json |

Use [local permissions](permissions.md) to decide whether full local inspection is appropriate. Never supply `--local-full` for research. See [search and research options](README.md#101-additions).

All array results accept --offset 0 and --limit 50 (1–500). Continue by count until a short page. Restart pagination if revision changes. List and search accept --id for an exact GEDCOM identifier. People also support --birth, --death and --birthplace as accent-insensitive substrings of recorded DATE and PLAC text. No conversion of uncertain dates. Name search includes aliases. People sort by name and ID, sources by title and ID, families by ID. Relationship edges are breadth first, depth 1–100 with a default of 3 for multigeneration commands. Partner links do not establish marriage. Source evidence follows an owner's citations. Source citations find references to a source.

Use discovery list with any combination of --target PID, --objective TEXT, --outcome TEXT, --status Pending|Accepted|Rejected|Imported and --date YYYY-MM-DD. Comparisons are exact. Objectives list previously recorded questions. Missing returns Core missing findings. Context also reports absent, unresolved or withheld family roles. Preview shows a claim and evidence grade. The exact import diff belongs to Studio. Project info includes format and recorded GEDCOM versions. Integrity checks the committed state and SQLite. Backup verification checks the managed database digest and integrity. Verify media in Studio.
