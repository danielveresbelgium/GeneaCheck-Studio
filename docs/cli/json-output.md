# JSON contract v1

One UTF-8 object per invocation with --format json, including usage errors. Read stdout independently of stderr. Fields are language independent. Optional domain fields can be absent, explicit null means unavailable, [] means no results and empty strings preserve blank GEDCOM fields.

```json
{"api":1,"version":"1.0.2","ok":true,"exit":0,"revision":1,"page":null,"data":{"revision":1},"error":null}
```

revision is the integer head when known, otherwise null. page is null or {offset,limit,count} with integer values. error is null or {code,key} with stable string identifiers. Failed validation may retain data for inspection. Check exit before consuming results.

| Exit | Code |
|---|---|
| 0 | success |
| 2 | invalid_arguments |
| 3 | project_not_found |
| 4 | permission_denied |
| 5 | project_locked |
| 6 | validation_failed or duplicate_submission |
| 7 | transaction_failed including file failures and existing destinations |
| 8 | internal_error |

## Data shapes

- Version returns {version,api}. Help returns {help}. Capabilities returns {commands,default,max_bytes}.
- Project info and create return {api,revision,format,gedcom[],metadata,statistics}. Metadata may be empty. Stats returns {INDI,FAM,SOUR} counts. Integrity returns {valid}. Revision returns {revision}.
- Records are {id,tag,value,children[]} with string fields and nullable id. Children are recursive. List, search and events return arrays. Show returns one record.
- Traversal returns [{id,via,role,family,generation}] with nullable family and integer generation. Person duplicates returns [{ids,score}]. Citation rows have {owner,address,citation} and owner evidence rows have {address,source,citation}. Citation is a record.
- Validation and missing return [{code,key,severity,entities,params}]. Duplicate validation uses code possible_duplicate and params.score without key. Severity is error, warning, missing or info. Any error finding sets exit 6 even outside the page.
- Context returns {objective,recorded,missing,pending}. One recorded row has id, names, facts as [tag,value,date,place], checks, families, relations, unresolved count and not_recorded or not_resolved_or_not_recorded. Pending contains only matching {id,kind}. History returns [{index,objective,date,status,outcome}]. Objectives returns strings.
- Dry run returns {valid,grade}. Submit returns {id,time,origin,kind,entities,approved,provider,revision,result}. Use id for subsequent retrieval. Discovery list adds id and target to history rows. GUI-only legacy identifiers are revision scoped. Refresh after edits. Show returns id, target, status, claim, evidence and available review and external metadata. Status and evidence return id and the selected field. Preview returns {target,claim,grade,status}.
- Backup create returns {id}. List and verify expose project, type, reason, date, size, version and managed id and sha when present. Export returns {output}. The JSON file itself contains records, findings and settings in Studio's existing exchange format.
