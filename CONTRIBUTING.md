# Contributing

Use a branch and synthetic fixtures. Read PROJECT_INSTRUCTIONS.md and ARCHITECTURE.md. Keep stable IDs, original GEDCOM bytes, history, human approval and both languages. Add regression tests and update app/reference.json alongside the external English catalog. Follow the build instructions in README and run validate_translations.py plus unittest discovery. Repeat CLI and MCP integration with FROZEN_CLI and FROZEN_MCP set to 1 after building. Never submit family files, credentials or provider logs. Contributions use GPL-3.0-only.

## Required documentation checks for releases

Include the [official online user guide](https://danielveresbelgium.github.io/Software-Documentation/) in every GitHub release description. Before publishing, verify the link in the draft and check both README badges and the first family tree tutorial. After publishing, open the guide from the live release and confirm that both language editions are available.

Build.bat stops before packaging if `python -B check_docs.py` fails. GitHub Actions repeats the offline check for pull requests, main and version tags. Keep the checker, Build.bat, docs and screenshots in the source bundle. Use the locked Windows build environment.

Before publishing a new version, review screenshots and signature status, then run the following in PowerShell. Supply the intended tag independently, the folder containing the four assets and the confirmed signing status. Pass `--skill PATH` for the companion catalog when available. Resolve any reported external link failures or record why a restricted site cannot be checked.

~~~powershell
$tag = Read-Host 'Proposed vX.Y.Z tag'
$folder = Read-Host 'Release asset directory'
$signing = Read-Host 'signed or unsigned'
python -B check_docs.py --tag $tag --assets $folder --signing $signing --external
if ($LASTEXITCODE) { throw 'Stop release' }
~~~

Compare the draft asset names and digests before publication using `--draft-id` with the numeric GitHub draft ID and the same asset arguments. This read-only check requires an authenticated GitHub CLI. After publishing, repeat the asset command with `--published` in place of `--external`. Never replace an existing release to fix documentation. Compare archived documents against their own tag when auditing a documentation-only change.

1. Read `VERSION` from `app/__init__.py`. Compare it with the proposed tag, Windows version resources, installer definition and current headings in both guides, the README, release notes and changelog. Limit stale-version detection to current product instructions. Exclude release history, dependency versions, protocol versions and separately versioned skills. Report file, line, expected and actual values.
2. Resolve local links, anchors and images against the Git tree using exact case. Check packaged paths separately inside both ZIPs. Require both languages to cover setup, portable use, SHA-256, signing status, upgrades and removal. Have a reviewer compare screenshots with a synthetic project in the tagged application.
3. Compare CLI groups and verbs, Core method signatures and all six MCP catalogs (three access levels with and without reports) with their references. Validate examples against the published schemas. Compare the companion catalog when available and flag a missing companion check explicitly.
4. Derive filenames from the version and compare the draft asset inventory with `SHA256SUMS.txt` and local file hashes. Require a human decision on signature status. Use `releases/latest` for general installation and immutable tags for historical references. During staging, latest can still point to the preceding release.
5. Fail on reproducible local mismatches. Retry external links with bounded timeouts and report transient or restricted responses separately. After publication check the latest stable tag, download redirects and update metadata. Preserve the results as a short job summary.
