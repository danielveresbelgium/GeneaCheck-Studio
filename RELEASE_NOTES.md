# GeneaCheck Studio 1.0.2

The family tree **Actions** button opens its menu at the cursor again. Before deleting a person, Studio identifies blocking family roles, research links and incoming GEDCOM references, including one-sided and nested links. Review the reported IDs before detaching anything. Confirmed deletions preserve Undo/Redo and the integrity of remaining records.

## Research across a project

* `project_possible_duplicates` compares names, life spans and visible relatives. Check ancestry paths and cycle warnings before considering a merge. The scan retains up to 32 recent people per name key and can miss pairs.
* `project_date_conflicts` distinguishes impossible sequences from uncertain dates. A baptism more than one calendar year after the latest possible birth triggers a warning by default. Set `baptism_years` from 0 to 100 for the current call.
* `project_relationship_audit` checks reciprocal links, family roles, cycles and parental ages.
* `project_missing_data` separates missing given names from missing surnames. It distinguishes a record without a citation from an event without one. A citation alone does not establish accuracy.
* With `--reports`, `source_get` retains ID and title and adds paginated citations, metadata and availability indicators. Extended text requires living-person access. Transcriptions may be clipped. The original document remains unopened.

Check coverage, privacy exclusions and revision before interpreting counts. Hidden relatives can conceal a cycle. Follow next_offset until null and restart if the revision changes.

## Muse Glimmer 1.5 30B field test

| Measurement | 1.0.1 | First 1.0.2 build | 1.0.2 QA |
|---|---:|---:|---:|
| Context used | 44.6k | 29.7k | 37.8k |
| Generation (tokens/s) | 61.1 | 55.4 | 56.6 |

In this task the QA build used 15.2% less context than 1.0.1 and produced a more complete and reliable research report according to the tester. The project revisions differed by one deleted person. These observations apply to this run only. Other workloads and hardware can yield different results.

## Install and connect to Unsloth Desktop

Install Microsoft's Visual C++ x64 runtime. Verify the Windows ZIP against its SHA-256 file and extract the entire folder to a new location. Open GeneaCheck.exe and save a copy of a project locally. Close the writer before connecting.

In Unsloth Desktop's MCP settings, add a local stdio server named GeneaCheck. For a single command field use

~~~text
"C:\Apps\GeneaCheck\geneacheck-mcp.exe" --project "C:\Research\Sample.gcs" --reports
~~~

For separate fields use the executable as Command and three arguments (`--project`, the absolute project path and optional `--reports`). Replace both paths. Only enable local commands on a trusted local instance whose owner allows stdio. The tested backend checks `UNSLOTH_STUDIO_ALLOW_STDIO_MCP=1`. Leave `--submit` and `--living` off for filtered read-only research.

Save, reconnect, refresh the tool list and enable tools for the chat. Run `project_info` to check revision and rights. Expect 17 tools by default or 21 with reports. Verify that `project_date_conflicts` accepts `baptism_years`. For project_locked, close the other writer. Keep the previous folder and a project backup for rollback.
