# Core session methods
Import Core from app.api. One session combines the following services so that changes share one connection, revision and approval scope.

```python
def __init__(self, path: Path, caps: frozenset[str]=DEFAULT, origin: str='internal', *, name: str='', gedcom: Path | None=None, readonly: bool=False)
def close(self) -> None
def project(self) -> Data
def save(self) -> None
def integrity(self) -> bool
def audit(self) -> list[Result]
def search(self, text: str='', tag: str='INDI', offset: int=0, limit: int=50, *, xref: str='', birth='', death='', birthplace='', fuzzy=0, visible=None) -> list[Record]
def get(self, xref: str, tag: str='INDI') -> Record
def relatives(self, xref: str, role: str='', depth: int=1) -> list[Relationship]
def citations(self, source: str, owner: str='') -> list[Data]
def workspace(self) -> Data
def validate(self, xref: str='') -> list[Finding]
def duplicates(self, xref: str='') -> list[Data]
def context(self, xref: str, depth: int=0) -> Data
def discoveries(self, target: str='', status: str='') -> list[Data]
def submit(self, data: Submission, *, dry_run=False, unique=False, client='') -> Result
def review(self, index: int, revision: int, status: str, verification: str='', *, claim: dict[str, str] | None=None, slot: str='', family: str='') -> Result
def delete_results(self, indices: list[int], revision: int) -> Result
def prepare(self, kind: str, **values) -> Data
def approve(self, preview: Data, *, resolve: bool=False) -> str
def apply(self, token: str) -> Result
def history(self, target: str='') -> list[Data]
def evidence(self, owner: str, address: str='') -> list[Data]
def backups(self) -> list[Data]
def backup(self, kind: str='manual') -> str
def prepare_restore(self, ident: str) -> Data
def structured(self) -> list[Record]
def validate_import(self, path: Path) -> Data
def export(self, path: Path, **options) -> None
def privacy_review(self, policy=None)
def revision(self)
def discovery_index(self, target='', status='', objective='', outcome='', date='')
def discovery(self, ident)
@staticmethod
def search_names(people, query, fuzzy=0)
@staticmethod
def name_rank(hit)
def events(self, xref)
def scoped(self, xref, objective)
def preview_discovery(self, row)
```

## Projects and exchange
Use a Path to open a project, name for a new .gcs or gedcom for a byte-preserving import to a new path. Use only one creation option. The context manager closes the connection. project returns api, revision, metadata and statistics by GEDCOM tag. save checks already committed state. integrity also runs SQLite integrity_check. validate_import checks decoding, round trip and parse and counts findings. structured returns all roots including unknown tags. export creates a new file, refuses replacement and delegates to Project or filtered Publication. GED and JSON are complete project data exports. For reports pass Options fields, for example kind="validation" with .csv, .md, .docx or .pdf, kind="workbook" with .xlsx, kind="website" with .html and kind="chart" with .svg or .pdf. PNG rendering stays in Studio.

## Genealogy and sources
Use get or search with INDI, FAM or SOUR. Search matches folded names including alternatives or source title, plus optional exact xref. Offset starts at zero. Limit is 1–500. Sort uses surname and given name or title, then original ID. NAME children include all variants. Read events and PEDI from nested children. relatives resolves both directions including one-sided family links. Select parent, partner, child or sibling. For ancestors or descendants use parent or child and depth 1–100. Generation 2 identifies grandparents or grandchildren. Multiple paths return edges, expanding each ID once. citations selects source and optional owner. evidence selects owner and optional event or family address such as @A@/DEAT:1. workspace returns tasks, evidence assessments and document metadata. No document bytes are embedded.

validate returns existing project findings, optionally filtered by record ID. duplicates returns scored candidate ID pairs. prepare validates a proposed relationship or change without saving. Invalid links raise errors. Use the returned diff and warnings for review.

## Change arguments
- person takes people=[dict(first="Ada",last="Hart",BIRT="ABT 1850")]. Additional supported fields include alt, SEX, OCCU, NOTE, RESI, DEAT and sources.
- family takes two people. father, mother, partner, child and sibling take id plus one entry in people. parents takes two. Entries may be existing IDs or new person dictionaries. Supply family for an existing FAM, slot for the partner role and ped for pedigree. join links id to family with no people.
- update takes id, tag (NAME, SEX or OCCU) and value for the first occurrence. delete takes id. detach also needs family.
- source takes fields with TITL and optional AUTH, PUBL, TEXT, NOTE, REPO or ABBR. citation takes source, address and fields such as PAGE or TEXT. Supply real references only.
- import takes indices and revision of accepted rows. See research guide.

## Recovery
backups lists metadata. backup returns the new ID for manual or protective sets. prepare_restore verifies digest and SQLite integrity for a managed set and returns its metadata. Use Studio for restore, legacy backups, media verification and scheduled retention.

## Additions in application 0.9.1

Core accepts readonly=True for an existing absolute project path. CLI origin coordinates shared read or exclusive write leases. revision() returns the head. search additionally accepts birth, death and birthplace text filters. events(xref) selects event records. scoped(xref, objective) restricts context to one person allowed by the saved privacy policy and matches pending questions. discovery_index(target, status, objective, outcome, date) accepts optional exact filters. discovery(ident) selects a review projection and preview_discovery(row) grades it without an approval. external_submission(data) decodes a bounded JSON object supplied by a trusted host. submit(data, dry_run=True, unique=True) validates and checks for existing fingerprints. Omit dry_run to save Pending and retain the operation id. The original submit defaults remain compatible. Short-lived leases must span validation and persistence. No schema migration.

## 1.0.2 · Scoped research

Use app.agent.AgentService with a fixed absolute local project path. The host chooses living, reports and submit at startup. app.audit consumes a Core View inside the existing read lease. It uses Families, check.span, ordering.tokens and archive.addresses. No transport or Qt import is required. Do not expose host flags as tool inputs.

~~~python
from pathlib import Path
from app.agent import AgentService
service = AgentService(Path("D:/Testdata/Voorbeeld.gcs"), reports=True)
page = service.call("project_date_conflicts", {"severity":"warning","limit":5})
print(page["revision"], page["data"]["by_code"])
~~~

See [contracts and examples](../mcp/onderzoek-102.md) and [input schemas](../mcp/tools.json). The MCP adapter validates the schema. Direct callers must respect the same limits. Legacy Core.duplicates retains its existing scoring algorithm. The scoped scan uses only visible name blocks. Core.prepare("delete", id=...) and the GUI share expansion.erase. ValueError identifies blocking references. Explicit detach is separate. Approval, apply, revision history and integrity checks are unchanged.


AgentService.call("project_date_conflicts", {"baptism_years": 1}) accepts 0–100 calendar years per call. Private ancestry never crosses a hidden person. See [coverage, source and relationship semantics](../mcp/onderzoek-102.md).

## Family branches in Studio 1.0.6

The single-record delete operation above is separate from the branch workflow. Studio uses `app.branch.preview` for a read-only plan and `app.branch.execute` after confirmation and backup verification. External clients use the [MCP tools](../mcp/tools.md). The CLI has no branch deletion command. `privacy_review` is for local review of exclusions. Keep its results private. `search_names` and `name_rank` rank candidates after visibility filtering.
