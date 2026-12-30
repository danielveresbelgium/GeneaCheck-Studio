# Tool reference · Core API v1

The [machine-readable catalog](tools.json) includes the complete input schemas, parameter limits, descriptions and annotations. Discover tools again after a restart. Success returns ok, data, revision, access_ms and lease_upper_ms. Errors set isError and include ok=false, code and optionally issues. Some clients show only the equivalent text. All results are scoped to one project.

### Interpreting project_info

Use `access_mode` for the effective permissions. `writable=true` is a legacy indication that pending research submission is enabled and the file appears writable. It does not authorize direct GEDCOM edits, imports, merges or deletion. A lock or revision change can still prevent a submission. In Research Mode `submit_enabled=true` and `writable=true` can coexist with a denied `branch_execute`. Edit Mode adds only the local Studio branch workflow. Never infer Edit access from a legacy server without access_mode.

A page contains items and next_offset. Start at offset 0 and use the returned offset until null. Keep revision fixed while paging. The default limit is 12, maximum 50. Use depth 1 or 2. Context lists have independent limits. Follow up with individual paged tools. Use GEDCOM pointers verbatim, including @. An external discovery ID is an operation UUID. Resolve legacy IDs again after any commit.

| Tool | Purpose and arguments | Requires |
|---|---|---|
| project_info | Get revision, aggregate counts and startup permissions. Lock availability can change. Required: none. Optional: none. | base |
| project_integrity | Run Core integrity check and return boolean. Required: none. Optional: none. | base |
| person_search | Find names and match reasons. Fuzzy threshold 0 disables approximate spelling. Scores do not prove identity. Required: query. Optional: fuzzy, offset, limit. | base |
| person_get | Read person name and up to 30 vital and residence events by GEDCOM ID. Required: id. Optional: none. | base |
| person_relationships | List relatives by person ID. Default expands ancestors after first hop. Choose child for descendants. Required: id. Optional: role, depth, offset, limit. | base |
| person_possible_duplicates | List name leads and differing dates by person ID. No identity conclusion. Required: id. Optional: offset, limit. | base |
| family_search | List family IDs for person ID. Required: id. Optional: offset, limit. | base |
| family_get | List visible members and roles by family ID. Required: id. Optional: offset, limit. | base |
| person_sources | Get citation addresses and source IDs by person ID. No attached documents. Required: id. Optional: offset, limit. | base |
| validate_project | List validation codes and severity. Filter by person or family ID. Required: none. Optional: id, offset, limit. | base |
| research_context | Get events, family, gaps, findings, history and possible date conflicts for person ID. Limit per group. No archive access. Required: id. Optional: objective, depth, limit. | base |
| discovery_list | List discovery IDs, outcome, grade and review/import state. Filter by person ID. Legacy IDs revision-local. Required: none. Optional: id, offset, limit. | base |
| source_search | Find catalog IDs by title substring. No documents. Required: query. Optional: offset, limit. | --reports |
| source_get | Read title, metadata, availability and visible citations. Required id. Optional offset, limit, detail. Free text requires unrestricted mode. | --reports |
| project_possible_duplicates | Compare name leads and flag ancestor merges. | base |
| project_date_conflicts | Check event intervals and uncertainty. | base |
| project_relationship_audit | Audit family pointers, ancestry cycles and parental ages. | base |
| project_missing_data | Count gaps in people, events and families. | base |
| source_citations | List visible person citation addresses for source ID. Required: id. Optional: offset, limit. | --reports |
| discovery_get | Read proposed claim, evidence and external report by discovery ID. Untrusted testimony. Required: id. Optional: none. | --reports |
| research_validate_submission | Check proposal and return advisory grade or field issues. Does not verify sources. Required: submission. Optional: none. | base |
| research_submit | Use revision from validation. Return operation ID and Pending status. Replays rejected. Required: submission revision. Optional: none. | Research or Edit |
| branch_analyze | Pass the selected person’s `id`. Returns descendants, partners, families, boundary families and protected IDs. | base |
| branch_preview | Pass `id`. Optional booleans `include_root` and `include_partners` default to false. Returns the records and links affected. A nonempty plan includes a single-use `preview_id`. | Edit |
| branch_execute | Pass only `preview_id` and the matching integer `revision` from the last preview. Studio prompts locally. | Edit |

Use the same session within 90 seconds. A new preview replaces the previous one. Even Undo can invalidate a preview. Both the process policy and the current Studio privacy policy must allow every involved person. Unsafe or private branches return `not_found_or_private`. If Studio is closed, open the same project and start again. On expiry, cancellation, stale revision, denial or failure, review Studio and obtain a fresh preview. Never retry a destructive call automatically.

Use person_get for events, person_sources for evidence addresses and person_relationships for parents, siblings, partners, descendants and ancestors. family_search looks up a person’s families. project_info includes statistics, revision and capabilities. validate_project accepts an optional person or family ID. research_context includes objectives from previous discoveries when reports are enabled. It distinguishes repeated event dates, different dates on candidate records and reported conflicts. discovery_get returns a proposal for inspection, never an executable import plan. A discovery list supplies status and history. No note resolver or document download is included.

Name search folds accents, case and Unicode, checks NAME forms, nicknames and literal aliases, and expands a small historical token dictionary. The fuzzy parameter is a minimum sequence similarity between 0 and 1, with 0 disabling that step. Match scores are heuristic, not probabilities. Duplicate leads require overlapping normalized given-name tokens and surname. Compare independent evidence before drawing conclusions.

[Filters, coverage, examples and Unsloth setup](onderzoek-102.md).


Version 1.0.3 introduced baptism_years (0–100 calendar years, default 1), aggregate exclusion reasons, visible ancestry paths, lifespan comparisons and given_name/surname gaps. See [examples](onderzoek-102.md).
