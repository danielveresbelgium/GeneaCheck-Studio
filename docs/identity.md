# Local identity checks (1.0.4 development)

Open a disposable project copy and choose **File → Check project integrity**. Use Previous and Next to inspect results. Go to section selects the owning task, evidence or document when available, or opens the discoveries workspace. Historical IDs and broken pointers are shown for comparison only. Compare the indicated revision with a trusted backup. A suspicion is not proof of damage. Detached history preserves past decisions. No findings means only that these checks found none.

**Save JSON** writes the revision and diagnostic codes to a new file. Pick a private local folder outside cloud sync. References may identify people. No automatic repairs. For large histories allow time for the scan. Refresh discovery handles using discovery_list after upgrading.

Use a local project copy. From the source tree run
`python -B -m app.identity "C:\Test\sample.gcs"`.
The command takes a shared lease, opens the project read-only and writes JSON to stdout.
Keep output local. It can contain identifiers. An empty list means no covered issue was detected.

* reused_id — a record disappeared and its cross-reference returned in retained history.
* unverified_discovery — missing, altered or legacy proposal binding. Review the original revision and evidence independently. Create a fresh proposal if warranted.
* missing_source or missing_link — check the reference against the appropriate backup.

No automatic repair. An address that still resolves may point to different content.
Discarded legacy history, unrelated copies and a fresh GEDCOM import cannot prove earlier ownership.
GEDCOM export preserves its own identifiers and omits project review metadata.
The current GCS schema is unchanged. Existing proposals without a binding cannot be accepted
or imported automatically. A change to a bound record, even an unrelated edit within it,
can require a new proposal. Merging does not redirect an old discovery.
Use this version for subsequent edits. Older writers do not enforce these guarantees.

## Address integrity (#6–#9)

An address such as @I1@/BIRT:1/SOUR:2 is a locator in a particular revision.
Never persist that string as the sole proof of citation identity. GCS stores
UUIDs for linked nodes in _referenceIds and associates them with research items
using _linkIds. Match the same owner, ancestor context, source and citation
details uniquely. Adding a citation alone does not redefine the parent event.
Conflicting or missing matches are retained in _detached, with prior revision,
status, caption and address. Review the earlier revision before manual relinking.
No load-time migration, GEDCOM extensions or SQLite schema changes are required.

The local audit reports certainty as confirmed (an observable reference error
or historical ID reuse), suspected (review needed) or history (intentional
detachment, not necessarily damage). A confirmed mismatch does not establish
which historical source is correct. Legacy target changes can also be edits.
The audit checks retained history through the current revision, not discarded
history or external files. Keep the output private.

A discovery created locally has its own UUID, distinct from a batch operation.
External operation IDs remain supported. Old temporary handles are deliberately
invalidated. Call discovery_list again after upgrading. The read-only fallback
for legacy items is revision-scoped. Unverifiable proposals still require fresh
review. Resolved findings retain owner, message, detail and original revision.
