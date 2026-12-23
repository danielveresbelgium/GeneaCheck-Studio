# 0.9.2 · MCP

Preserve D:/GeneaCheck-pre092 and earlier releases. Use synthetic data for every write. MCP exposes only the fixed project through Core AgentService. Keep stdio separate from logging, default to filtered reads and leave approval to Studio. Run validate_translations.py, unittest discovery, Build.bat and rerun tests with FROZEN_CLI and FROZEN_MCP set to 1. Exercise both shells, three GUI checks and benchmark_mcp.py. Maintain bilingual evidence display. No publication or Phase 3b without further direction.

# Ontwikkelafspraken

## 0.9.1 · CLI

Use only synthetic projects. Preserve D:/GeneaCheck-backup-before-091. Keep CLI operations behind Core v1. No approval or import flags. Maintain the shared writer lock, bounded external input and separate JSON stream. Run validate_translations.py, unittest discovery, Build.bat, then repeat test_cli.py with FROZEN_CLI=1. Exercise both shells, all three standalone GUI checks and benchmark_cli.py. Verify archives privately and reserve 1.0.0.


## 0.9.0 · Core API

Keep app.api headless and use Project.change. Run tests/test_api.py via unittest discovery, the synthetic example and packaged checks. Keep adapter permissions host-controlled. No public CLI or server in Phase 1.

## 0.8.0 maintenance

Keep project metadata in revisions and leave original imported bytes intact. Route changes through Project.change. Preserve transactional history independently of scheduled copies. Tag critical batches once. Back up before any future migration and before restore. Never prune manual, protective or legacy copies. Exercise recovery with managed files and 100 ordinary edits. Run validate_translations.py, unittest discovery, the benchmark and packaged --smoke-test, --review-check and --project-check using fresh synthetic output folders for the latter two. Update the external packs and synchronize the English fallback. Preserve historical identifiers.

## 0.7.0 research boundary

Preserve D:/GeneaCheck-backup-before-070. The earlier offline mandate remains the default. The release brief authorizes opt-in configured providers and specifically verified source requests only. No silent retries or forwarding. Keep secrets in user-bound DPAPI storage. Never put keys in URLs, fixtures, logs or project data. Use the published Open Archives example for an isolated live check. Run all unit tests with synthetic projects and keep remote dependencies out of the suite.

Treat model output and imported material as inert. Preserve original readings, uncertainty, dependencies, conflicting testimony and the distinction between index, document and inference. Require non-name corroboration. Add tests for supported, conflicting and unsupported claims when extending import. Keep exact previews, backups, history, both languages and the existing schema. Check the packaged executable separately.

- Gebruik synthetische testgegevens en bewaar echte genealogische gegevens buiten de bronmap.
- Lees een importbestand alleen. Laat bestaande doelen ongemoeid. Gebruik transacties en maak veiligheidskopieën volgens het beleid van 0.8.0. Test ook het herstel.
- Bewaar onbekende regels en hun volgorde. Blokkeer verliesgevende conversies. Voeg personen nooit automatisch samen.
- Leg iedere nieuwe controle vast met correcte, foutieve en onzekere voorbeelden. Werk beide interfacetalen bij.
- Draai de tests uit README en start de gebouwde versie vóór oplevering. Publiceer niets zonder opdracht.


## Release 0.3.0 onwards
- Keep the 0.2.0 archive intact. Work with synthetic projects only. Preserve the existing schema, original bytes and historical revisions.
- Maintain English as default and Dutch as an option. No remote services or unattended merges.
- Treat every score as a triage aid. Keep matching bounded. Never infer identity from spelling alone.
- Build merge proposals on a detached tree. Require explicit conflict decisions, preview, confirmation, pre-merge backup and in-transaction verification. Block ambiguous references and loss of custom structures.
- Test both identifier choices, rollback, undo/redo across reopening, encoding and export. Preserve the two original test modules. Run the benchmark and packaged smoke check before release.


## Release 0.4.0
- Preserve the 0.3.0 snapshot. Use synthetic data for every write, automated test and screenshot.
- Use the wheel-protected combo class from app.widgets for data entry. New source, citation, research and document changes must enter Project.change.
- Do not silently deduplicate family references. Explicit review is required. Preserve compatible annotations and refuse unresolved conflicts.
- Preserve external originals. Create managed copies exclusively, verify content, store relative paths and retain copies across Undo and Redo.
- Keep assessments independent of validation and never infer verification from a citation. Warn about project-only information before export. Run PDF and image smoke checks in the standalone executable.


## 0.5.0 publication checks
Preserve releases/0.4.0. Sort presentation rows only. Do not write revisions during export. Use the filtered Publication for every report and never embed the raw project in the website. Test generated files for sensitive strings, spreadsheet formulas and active markup with fictional inputs. Exercise offline navigation and inspect rendered pages, all sheets and chart tiles. Confirm the packaged smoke test from the installed path.


## 0.9.3 RC1

Preserve D:/GeneaCheck-pre093. Keep filtered source scope, sidecar checks and human approval. Run all 181 tests, native packaged GUI checks, both frozen modules, synthetic Codex and benchmarks. No publishing without authorization.
