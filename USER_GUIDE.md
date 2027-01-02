# GeneaCheck Studio 1.0.8 · GEDCOM encoding and verified full export

**Full GEDCOM export.** Choose Complete tree data → GED. Preview is optional. Review findings and confirm each time. This includes living people, notes, sources and media paths regardless of research privacy settings. No media files are copied. Choose a new local file. Cancellation stops publication. Verification checks reconstruction and findings, not complete standards compliance. Keep your original project and documents folder for history and project-specific information.

## Preserving privacy and revision history

Cancel a pending branch removal in the MCP client or in Studio. A client that sends the MCP cancellation notification withdraws the pending request, including an open confirmation. A timeout in the client alone does not guarantee delivery. If Studio still shows a prompt, cancel there too. A backup may already exist. Check project history if the connection failed around confirmation. Cancellation cannot reverse a committed revision. Use Undo in Studio if appropriate. Never retry a deletion automatically. Start with a new analysis and preview.

For a public report, leave contact details disabled. The filter keeps valid ISO dates and historical year ranges such as 1850-1910. Explicit telephone labels take precedence. Review ambiguous number strings and free text before sharing. Names are matched as whole tokens even in large trees. A protected NN no longer changes Hannover. Check the places and source citations in the preview. The separate year-only birth setting still applies.

Markdown exports now use matching column counts in project findings, validation, duplicate review and workbooks. A line break inside a cell stays in that cell. Existing projects keep their revision history and reserved identifiers without conversion.

## Family branches and MCP access

Children are displayed by BIRT/DATE, using the first possible day for partial dates. Unknown, invalid and conflicting dates come last. Ties and that final group retain CHIL order. Baptism dates are never substituted. The GEDCOM order stays intact. Chart exports respect masking and year-only settings.

In **Settings → Connect an AI client (MCP)** choose the project and client, save the access limit and copy the configuration. Restart the client and check project_info.access_mode. Read-only is the default. Research Mode allows pending submissions only. The legacy writable field reports submission capability. Edit Mode adds only branch deletion with local approval. Explicit --submit continues to enable Research on older configurations until you save a policy.

For GeneaCheck Research Skill 0.1.2, review branch_analyze and branch_preview before requesting branch_execute. Keep this project open in Studio and close other dialogs. Check the locked options and confirm locally within 90 seconds of preview. Cancellation, expiry or revision changes require a fresh preview. Branch deletion always requires a verified backup, even when optional protection is off.

Research Skill 0.1.2 is optional and supplied separately. See the [MCP workflow](docs/mcp/configuration.md).

## Installation and updates

### Download and verify

1. Use Windows 11 x64 and install the [Microsoft VC++ x64 runtime](https://aka.ms/vs/17/release/vc_redist.x64.exe). Local use after installation requires no Python, GPU, account or internet connection. Allow space for revisions, documents and backups.
2. Open **Assets** on the [latest stable release](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/latest). Choose `GeneaCheck-Studio-<version>-Windows-x64-Setup.exe` for per-user setup or `GeneaCheck-Studio-<version>-Windows-x64.zip` for portable use. Get `SHA256SUMS.txt` from that same release. Skip the source archives for Windows installation.
3. In PowerShell, run the following and paste the full path without enclosing quotes.

~~~powershell
Get-FileHash -LiteralPath (Read-Host 'Downloaded file path') -Algorithm SHA256
~~~

Compare all 64 characters with the entry for that exact filename. Stop if missing, different or of uncertain origin. If the Windows files are **not digitally signed**, verify their origin carefully. [Microsoft Defender SmartScreen](https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation) may warn based on file and publisher reputation or show an unknown publisher. A matching hash cannot authenticate the publisher. Keep protection enabled. Cancel if unsure, if malware is detected or if your organization blocks the file.

### Install, replace and remove

- **Before starting** — Keep projects, backups and media outside program folders. Before upgrading make an independent copy including linked documents. Close Studio, CLI and MCP.
- **Setup** — Run the verified installer. Upgrade in the same directory. The Start menu shortcut is included. Desktop shortcut and **Open with** for `.gcs` are optional. Choose the default app in Windows.
- **Portable** — Extract the complete ZIP into a fresh directory. Keep `_internal`, locales and docs beside `GeneaCheck.exe` and launch it. Retain the previous folder until you verify a project copy.
- **After changes** — Check the MCP path, restart the client and inspect `project_info`. No schema migration is required for 1.0.8.
- **Removal** — Disconnect the MCP client first. Use **Settings → Apps → Installed apps → GeneaCheck Studio → Uninstall** or remove only the extracted program folder for portable use. Review retained preferences, keys and data separately.

### Update checks

In **Help → Check for updates**, review stable release notes. **Check GitHub at startup** is off by default. Enabling it sends one public HTTPS request per normal startup. GitHub sees ordinary connection metadata such as IP and user agent. Studio sends no project data, tracking identifiers or telemetry. Offline checks never block opening a project. Startup failures are silent. Manual checks report errors.

Select Download and verify, then a local folder. Studio checks the expected file name, size and GitHub SHA-256. A digest from the same source does not prove publisher identity. For the installed edition, run the verified setup yourself only after consent. For portable use, extract into a fresh directory. Never overwrite your working copy. Installation is manual.

## Project integrity

Open a disposable project copy and choose **File → Check project integrity**. Use Previous and Next to inspect results. Go to section selects the owning task, evidence or document when available, or opens the discoveries workspace. Historical IDs and broken pointers are shown for comparison only. Compare the indicated revision with a trusted backup. A suspicion is not proof of damage. Detached history preserves past decisions. No findings means only that these checks found none.

**Save JSON** writes the revision and diagnostic codes to a new file. Pick a private local folder outside cloud sync. References may identify people. No automatic repairs. For large histories allow time for the scan. See [diagnostic coverage](docs/identity.md). Refresh discovery handles using discovery_list after upgrading.

## Privacy settings

Open **Privacy & Research** in Studio settings. Choose a mode, inspect excluded people and reasons locally, then save. Restart MCP and check `project_info` for `privacy_mode` and `age_threshold`. The Windows profile stores this choice across projects. It does not change GEDCOM records.

* **Strict privacy** (`strict`) requires recorded death or qualifying burial evidence. Check empty DEAT tags, which count as death unless contradicted by DEAT N.
* **Historical research** (`historical`) also admits presumed deaths. The latest possible birth, baptism or christening must be at least 120 years ago by default (adjustable from 1 to 999). For a year alone, count from December 31. Unknown and potentially living people stay hidden.
* **Unrestricted local research** (`unrestricted`) includes living and unknown people. An MCP host can forward results to cloud services. Use only with permission and a trusted client.

First launch with empty Studio settings initializes historical mode. Existing profiles without a policy start in strict mode. Missing or invalid settings fall back to strict when read. Pin `--privacy strict` for sensitive projects and remove legacy `--living`. For branch tools, both the saved privacy policy and the server filter must allow all affected people. Review free text separately because partial names and indirect clues can remain.


Tree Actions opens at the cursor. Deleting a person now requires an independent record. Inspect the reported IDs and roles in the GEDCOM editor. Review and explicitly detach relationships only when intended. Check research references and use Undo or Redo after confirmation. See [MCP tools](docs/mcp/tools.md).


## External research

In Settings choose Connect an AI client (MCP). For a first connection use a synthetic copy and leave every permission unchecked. Copy the entry and follow the host-specific instructions. The client launches the server. Check project_info before sharing more.

Open a local project explicitly. Follow the [MCP guide](docs/mcp/README.md) to give a client read-only access. Enable pending submissions only for a trusted host. Close or reopen your project after a client submission to refresh its revision. In Research Discoveries select a row and scroll below the overview for the full summary, consulted sources, quoted material, competing interpretations, next steps and submission details. Source access and identity are supplied by the researcher. Check the original independently. The outcome describes the investigation. The evidence grade describes the claim. Save research report writes UTF-8 text. Only a human reviewer can accept and confirm the import. Keep reports private.


## Start without an existing tree

Choose **New Project** on the welcome screen, toolbar or File menu, or press Ctrl+N. Enter a name without the .gcs extension, choose an existing writable folder and optionally add a researcher and description. Metadata stays in the project. Finish or cancel the current editor first. The app verifies the current saved revision and refuses to replace an existing project.

Choose **Add First Person**, enter a name and any known facts, then save. The tree opens with this person as root. Use the tree actions to add parents, partners and children. Search and choose **Set as root** to change focus. Save Project checks the automatic save. Save Project As copies the entire history. Use Export & Reports for GEDCOM or a publication.

## Recovery and languages

Open **Settings → Backups**. Automatic backups run while the project is open. Choose once per session, local calendar day (default), ISO week starting Monday, or disabled. Keep 5, 10 (default), 20, 50 or unlimited scheduled copies. Cleanup runs after the next successful scheduled copy. Critical protection is on by default for merges, discovery imports, deletions and large batches. Restore and database migration always require protection.

Use **Create Backup Now** for a permanent checkpoint. **Open Backup Folder** locates the .gcs.backups directory. Keep each dated folder intact. **Manage Backups** lists copies with time, type, reason, size and version. Select one, choose **Restore from Backup**, confirm and choose a new .gcs file. The current project gets a protective copy and remains untouched. Restore checks the database and managed files across history. Linked external files remain separate. Keep the original .documents folder for old .bak files. If a copy fails, check space, permissions and missing or modified documents before retrying.

Only scheduled copies expire. Manual, protective and legacy copies stay until you explicitly select **Delete Selected Backup** and confirm. Store independent copies on another device.

Choose a language under Settings. To install a translation, open **Translation folder**, copy the JSON file there and restart. English supplies missing labels.

## Reviewing research

In **People** and **Families**, look for **Bennett, Thomas** or type **Thomas Bennett**. Names follow GEDCOM surname boundaries and prefixes. Unstructured names remain intact. In **Family Tree**, right-click a card. **View siblings** compares recorded parents across families. A generic sibling label means the records do not establish full or half status. Double-click to change the root. **AI Research** selects the person on that card.

**Immediate family** is the initial scope. Choose **Selected only** to withhold relatives’ details or **2 generations** for grandparents. Check the preview for excluded people, missing links and unresolved references. Names and notes may still identify living people. Do not send sensitive information without permission. The saved result can contain the submitted text, raw response and evidence in **Advanced technical details**. Protect projects and backups accordingly.

**Discoveries** and **Research Discoveries** share the same controls. Search a name, objective, excerpt summary or source. Click a heading to sort, drag its edge to resize and scroll for more columns. The outcome describes the research. The review column records your decision. A blank date means no date was recorded. Older website and access details stay unverified.

Selecting AGATHA or launching a browser proves no search or retrieval. Paste permitted evidence and enter the actual record title, repository, reference and record URL where known. An Open Archives index hit is a lead. Supply a checked transcription from the record separately. An empty model response does not establish that an archive has no results. Declined, failed and inconclusive searches never authorize an import.

**Reject** keeps a result visible. Select rows with Ctrl or Shift and use Delete or right-click. **Delete operation** includes other proposals from the same saved request. Earlier proposals without request identifiers remain independent. **Delete rejected** and **Delete all** apply across filters. Check the count. Deletion keeps imported facts, documents, citations and import history. Close the dialog and choose **Undo** to restore the most recent deletion. Undoing an earlier import is a separate revision action. Revision history and backups retain deleted material.


## AI Research Assistant

1. Start a compatible inference server separately. In Settings → AI Providers choose Add. Enter the API prefix including /v1 when required. For local HTTP use 127.0.0.1 and the actual port. Use HTTPS elsewhere. Enter credentials only in the password field. Test connection reads the model list. Discover / refresh fills the editable model selector. A list is no guarantee of successful chat. Set context, output and timeout to match the server. Save changes. Set as default puts a provider first. A URL change drops its saved key unless re-entered. Use Forget key or Remove to retire it.
2. Under Research Sources select an entry to edit or Add a new one. Record coverage, login and copying conditions. Website modes stay manual except for Open Archives at https://www.openarchieven.nl with Official API explicitly selected. In AI Research select that source and choose Search Open Archives. Only the historical name you type goes to the archive after approval. Choose an index hit to replace the draft. Check the original before reclassifying. Prepare search builds local terms. Open website uses the browser without attaching the query.
3. Open a project. Use the AI Research menu from any workspace or the sidebar. Verify the selected person, especially with families, tasks or sources. Tick multiple goals and optionally write a question. Check the initial family scope. Depth counts relationship steps, up to eight, with at most twelve people. Without permission, anyone lacking explicit death or burial evidence is excluded or blocked. This filter cannot recognize private information in pasted text, images, titles or notes.
4. Supply a short authorized passage, exact source URL and locator. Choose the evidence category yourself. Include repository, record ID, register, page and document reference. Use the viewer's AI Research button for its current transcript. Scriptum Studio text exports work as UTF-8 or BOM-marked UTF-16. For a GEDCOM select a small excerpt after loading. Never submit the full file. For a scan use a vision-capable provider and attach an image. A JPEG copy is transmitted. Preserve and verify the reading against the original. No transcript is replaced.
5. Check rights, enable remote processing only if intended and inspect the request including the named attachment. Send once starts the request. Cancel stops local waiting. The server may continue processing. Reduce evidence or increase the server budget if truncated. A nonconforming response is discarded. Save for review writes project metadata and evidence to revision history.
6. In Discoveries compare evidence, identity, conflicts and possible namesakes. Edit a proposal or reject it. Accept requires a written check beyond name agreement. For a child or partner select the existing person's GEDCOM role. For siblings choose the shared family. Use the family selector to extend an existing family. Otherwise a new family may be created. Direct conflicts, hypotheses, index-only leads and unsupported values cannot be imported. Use the existing editor after independent investigation for corrections.
7. Ctrl-select accepted rows, preview all additions and warnings, then confirm. Plus lines are additions. Existing events stay intact. If a candidate may be the same person, cancel and use existing comparison tools. Imports create new source records. Check duplicates. Undo or Redo covers the batch. Verification notes and source links appear in GEDCOM. Full excerpts remain in the project and its backups. Protect and review both before sharing.

## Expand a family

1. Choose **People → Add Person**. Leave unknown facts blank. Try a year, “about 1850” or “1840–1855”. Separate alternative names with semicolons. Tick existing sources. Create a new source in Sources first if needed. Similar names are suggestions. Review the candidates before saving.
2. Open **Family Tree**. Select a card for shortcuts above the chart or right-click it for all actions. Turn off **Suggestions** for a clean view. Exports omit the shortcuts. Use Fit if added relatives lie outside the current zoom.
3. Choose **Add Parents** and visit both tabs. Each accepts a new or existing person. For only one parent use Add Father or Add Mother. Choose an existing family to fill an open role or New family for a separate relationship. Use **Link parental family** to join an existing set of parents. Check the relationship type. A parent added to a family applies to every child in it.
4. Choose **Add Spouse** or **Add Partner**. Check the selected person’s role. Leave marriage fields empty unless documented. Enter the date or place to record a marriage. A separate family can represent another union. Record separation in its own notes field.
5. Use **Add Child** in the tree, the saved person editor or Families. Select the intended family. New family starts with one parent. For **Add Sibling**, choose a shared family or the half-sibling option naming the one shared parent. A new family with no parents can group siblings until parents are known.
6. In **Families → Create Family**, the first tab is the father/first partner role and the second is the mother/second partner role. Leave the second open for a single partner. For a known mother alone, start with her card and use Add Child with the mother role. Edit an existing family to change individual members.

**Remove Relationship** detaches the selected person from an entire family. Review all children before detaching a parent. **Delete Person** removes the record and its own notes and citations. Review the summary and expanded details before confirming. Reassign research and document links first. Protected annotations and unresolved references can block removal. Shared records remain.

Use Cancel at a warning to reconsider or enter a reason and accept to store the reason in revision history. Undo and Redo cover the whole change. Workbook offers Excel, CSV and Markdown. CSV and Markdown use one row per populated field. Check scope and privacy before sharing. Full GEDCOM and JSON contain private data.

## Saving projects

After opening a project, check its name and location beside the save buttons. Hover for the full path. Finish drafts with the editor's own save button. Record edits and transcription drafts show an unsaved indicator. Confirmed edits are committed automatically.

**Save Project** (Ctrl+S) checks the active revision on disk and confirms success in the status bar. It adds no revision or backup. **Save Project As** (Ctrl+Shift+S) opens a new independent .gcs copy with its own history, review decisions, research and managed documents. Choose a fresh name. Missing or changed managed files can block copying even if only an older revision uses them. Keep the matching .gcs.documents folder beside each project. External links still point to the same external files. Previous .bak files stay with the original.

Use **Export & Reports** for GEDCOM or publication files. Choose a format, refresh the preview, export and select a new filename. Existing files are protected. Keep the original GEDCOM and the project separately.

## Your first five minutes
1. Select **Try an example project**. The Bennett family is fictional. Each click creates a separate project under your local application data folder. For your own tree, choose **Open a GEDCOM file**, select the file and give the working project a new name ending in .gcs. Use **Open an existing project** to resume.
2. Checks run on opening and after every confirmed edit. Select **Run checks** at any time. Overview counts people, families, sources and findings. Select a severity and choose **View findings**.
3. In **Findings**, choose **Parent born after child** from the issue list. Select the row mentioning Thomas and Eleanor Bennett, then **Review Issue**. Compare their birth dates, places, ages and sources. A negative age means the child appears to have been born before the parent.
4. Verify the evidence before editing. The example contains invented references and supplies no correct replacement date. Use **Validate Changes** to preview a correction. **Save Changes** records it and checks the whole tree. **Cancel** discards your draft. Finish or cancel edits before opening a different record.
5. Choose **Export & Reports** to create a new file. Keep the original and the project.

## Interpret the results
An **Error** indicates a direct contradiction or structural problem. A **Warning** calls for investigation. **Missing Information** identifies a gap such as an absent source. **Information** includes dates that require manual interpretation. A finding describes the recorded evidence and cannot decide which historical account is true.

Use search and the severity, issue, status and person filters together. People sharing the same name can be distinguished using their dates, places and relatives. Select **Open** to keep investigating, **Reviewed** to record that you checked, or **Accepted Exception** for an anomaly that has a documented explanation. Add a review note and save. These decisions do not remove an issue from the current checks. Select **Resolved** in the status filter for previous findings that rechecking has cleared. A missing or unreadable date can prevent confirmation. History and Undo allow you to inspect an earlier revision.

## Edit records
- **People** opens the person form. Use the first fields for given names and surname. Below them are alternative names, sex, dates and places, occupations, residences, other events, notes and sources. Scroll down for family links. Select an existing source to cite it. **Sources** edits existing source descriptions.
- A year, a month and year, or a full date is enough. English examples include 1850, March 1850, 3 March 1850, about 1850, before 1850, after 1850 and 1850–1855. Keep unfamiliar historical expressions as recorded. Check the calendar manually if flagged. Never make up a day or month to fill a gap.
- **Families** shows parents, partners and children. Type part of a name and select a result. Check the birth details before choosing. Use **Add child**, **Remove**, or choose a replacement directly. Set the child’s relationship type when known. Select **Restore missing links** to rebuild missing links for the people shown. Saving updates the family and corresponding personal links in one revision. A cycle or a link with extra information at risk can block saving.
- **Duplicates** compares two records. Green indicates equal displayed text, amber indicates different entries and grey indicates missing information on one or both sides. A difference may just reflect two levels of detail. Edit either person or add a note and choose **Not duplicates** or **Review Later**. These two buttons save immediately. Only the separate merge wizard can combine people.
- **Settings** switches between English and Dutch and between light and dark themes. With a project open, adjust checking limits and date uncertainty. The optional **Advanced GEDCOM Editor** exposes original lines. Reserve it for technical work. Manual link changes there bypass the guided relationship safeguards.

## Storage and export
Every confirmed edit creates a revision in the local project. Undo and Redo move one revision, including multi-person changes. A new edit after Undo replaces the redo branch. Routine changes use revisions. See Recovery and languages for full backups. Use one window per project, keep private data secure and monitor free disk space.

GEDCOM exports the complete tree in the imported version. Current errors and warnings remain visible before export, even when reviewed. Verification rereads the file and compares the recorded data and findings. It cannot certify historical accuracy. Media links remain references. Preserve the relative locations of linked files.

CSV and Markdown list current findings. JSON contains the record text, current findings and checking rules. The numeric severity order starts at 0 for Error, then 1 for Warning, 2 for Missing Information and 3 for Information. Status 0 means Open, 1 means Reviewed and 2 means Accepted Exception. Keep the project for resolved items, decisions, notes and history.


## Family Tree

To review a branch, select a person and choose **Actions → Delete family branch**. The preview covers all generations, including collapsed branches. The selected person and partners are excluded by default. Review the people, families and links to delete and keep after each option change. Protected people stay in the project. Cancel is the default. Confirm only after checking the preview. Studio verifies a backup before deletion. Use Undo or Redo to move between revisions.

![Studio 1.0.5 showing three fictional descendants with both options off](docs/screens/branch-en.png)

Open Family Tree. Search for a name, select a result and press Set as root. The root is green. The outlined card is selected. Use Immediate family, Ancestors, Descendants or Combined. The generations control limits vertical depth. The chart draws up to 180 people. Set a closer root to explore a crowded region. A shared ancestor appears once, with multiple links.

Drag the background to pan, use the wheel to zoom and press Fit to recenter. Select the minus or plus on a card to fold or reopen its branch. Solid green denotes a recorded marriage. Dotted green denotes a partnership without an affirmative marriage event. An amber dashed branch marks a different child relationship. Inspect the family for the recorded type. Double-click to edit. Right-click or choose Actions for relationships, navigation and review. Click the alert count to investigate. A question mark means the year is unknown.

## Creating and linking
Choose People and Add Person for an unrelated entry. From a selected person choose Add parent, Add partner or Add child. Families also offers Create Family. Choose the anchor person, an existing family where appropriate or New family, and check the role. Select Link an existing person when the person is already present. A similar-name warning does not stop you from creating a different person. Check all names, dates, roles and child relationship types before saving. One Undo reverses the complete operation.

## Comparing candidates
Open Settings and Duplicate detection. Adjust the minimum score and evidence weights. Put equivalent given names on one line separated by spaces. Use separate lines for different groups, including different languages. Review candidates in Duplicates. Positive numbers show supporting evidence and negative numbers indicate conflicts. Blank facts add no points. A score of 90 is not a 90 percent probability. Common names, shared addresses and repeated citations may refer to different people. Check both family trees and original sources. Use Review Later whenever evidence is incomplete.

## A controlled merge
1. Select Start Merge. Compare both people, including the sources and family members. Stop if the identity is uncertain.
2. Choose the person whose identity will remain. For each offered conflict choose A, B, a verified value, or both where available. Keeping both retains complete events. Use that option consistently for all differences in that event. Other recorded names remain alternatives.
3. Validate and preview. Check any omitted values, sources, family links and outstanding findings. A citation from one entry may not support the other entry’s chosen date. Keep both events if their separate evidence must stay attached. Resolve blocked links or ambiguous custom fields before proceeding. No changes have yet been saved.
4. Only when satisfied, check the confirmation box and choose Confirm merge. The merge creates a revision and, by default, a protective backup. Families remain separate. Look in Findings for similar families.

Select the merge in History and press Merge details to inspect the saved choices and original records. Undo the merge as one operation, even after reopening. Redo restores it until you make a new edit on the earlier branch. Avoid simultaneous editing in different windows.


## Family corrections
Scrolling a closed selector moves the surrounding form. Open a list to browse its choices. If a family role occurs twice, open the finding or affected record and choose Review repeated link. Compare the annotations before confirming. The tool keeps one reference and combines compatible details. If relationship types conflict, it stops for individual review. A person may legitimately belong to more than one family.

## Sources and citations
1. Open Sources and choose New source. Give it a title and select a type. Record the issuing authority, repository, publication, reference, collection, register, folio, URL and access date as known. Use the search box and type filter to retrieve it.
2. Select the source. Citation Manager lists its citations and the associated claims. Choose + Citation, type a name and select the correct person, family, name, sex or event occurrence. A birth record may support a birth event directly. Enter page, entry, notes, extracted text and citation quality as appropriate. Repeat to cite several sources for one event.
3. Choose Open record or Edit citation on the selected row. A person or family form also opens its citations. Save other edits before switching. Linked sources cannot be deleted.
4. Open Source checks. A broken pointer is a technical error. A missing event citation, incomplete locator, similar title or uncited record is a research lead. Check a possible duplicate title against the archive and reference.

## Documents

Keep projects and media on a local disk without redirects. Studio skips network files during automatic checks and reporting. “Not checked” means Studio could not safely check the location. When opening an existing network document, review the displayed path. Grant one-time access only if you trust the destination. Windows may authenticate you to the server. If unsure, link a trusted local copy instead. Studio blocks symbolic links, junctions and some cloud folders.

Choose Import document. An external link leaves the file where it is. A managed copy uses extra space and remains usable without the original. Choose an image (JPG, JPEG, PNG, TIFF, WebP), PDF, plain text or Markdown. Add a description, type, date, sources, people or families and notes. Identical content is identified by its hash. Multiple links are allowed deliberately.

Select Open viewer. Drag an image to pan, use the wheel or zoom buttons, Fit page, 100%, Rotate or F11. Rotation only affects viewing. PDFs also have previous and next page controls and Fit width. Toggle Transcription panel to read side by side. Import UTF-8 or BOM-marked UTF-16 TXT or Markdown from Scriptum Studio or another program. Imported text appends to existing text. Save transcription before closing. No OCR is performed.

For a missing document choose Relocate File and select an identical file. A different hash requires a new import. When moving the project, close it and copy the .gcs file and its adjacent .gcs.documents directory together, keeping their names. External paths must still be valid. Back up files separately from the database. Undo and Redo restore project data and never delete managed copies.

## Research and export
Choose Research to create a task. Link it to a person, family, event, source, citation, document or finding. Add priority, notes and relevant links. The creation date and completion date are maintained automatically. Search the list or filter by status.

Use Evidence or Assess evidence to record an independent decision, reasoning, conflicting information, verification date and notes. A citation never confirms a claim automatically. Unassessed claims remain unverified. Recheck links after reorganizing events or merging people.

GEDCOM contains the tree, supported source fields, citations and existing media references. Additional archive fields and entry numbers use custom tags that other applications may ignore. Documents added in the new manager, transcriptions, research assessments, tasks and revision history stay with the project. Exports are not complete project backups.


## Export & Reports
1. Click a People or Families heading to change order. Surname prefixes count as part of the name. Unnamed records come last by default. Search and select a subject. For a chart of expanded branches start in Family Tree. For a filtered report first filter Findings.
2. Open Export & Reports. Choose a report and a compatible scope. Use Family history for recorded facts by generation. Unconnected people can appear separately. A citation indicates where information came from. Check the assessment before treating it as verified.
3. Choose language, title, author, page size, orientation and content. For a large chart use tiled PDF or SVG. Use PNG for an image, Word for editing, Excel for filtering and HTML for a searchable site. Open the saved HTML in a browser with JavaScript enabled, even offline.
4. Review Privacy. People without clear evidence of death are protected by default. Exclude them or show private labels. Review date precision, contact details, notes and document permissions. Some filters suppress all free text and media because a scan or transcription can identify people. Only enable full research text for trusted recipients. Review titles, author names and every attached image manually.
5. Refresh preview. PDF and charts show rendered output. Other previews summarize content. Check warnings and use a new filename. Save a preset to reuse layout options and check privacy again on each run. Nothing is published automatically.

Complete tree data sends all records to GEDCOM or JSON without privacy filtering. Keep these files private. Reports can include selected research details, but retain the project and document directory for recovery.


## Install and connect to Unsloth Desktop

Follow [installation and updates](#installation-and-updates). Use a local test project and copy the generated Unsloth command from Studio. The example below requests read access with reports. Keep Studio open on the same project for branch execution.

In Unsloth Desktop's MCP settings, add a local stdio server named GeneaCheck. For a single command field use

~~~text
"C:\Apps\GeneaCheck\geneacheck-mcp.exe" --project "C:\Research\Sample.gcs" --reports
~~~

For separate fields use the executable as Command and two required arguments plus an optional flag (`--project`, the absolute project path and optional `--reports`). Replace both paths. Only enable local commands on a trusted local instance whose owner allows stdio. The tested backend checks `UNSLOTH_STUDIO_ALLOW_STDIO_MCP=1`. Use `--privacy strict` without `--submit`, `--edit` or `--living` for strict read-only research.

Save, reconnect, refresh the tool list and enable tools for the chat. Run `project_info` to check revision and rights. Expect 18 tools by default or 22 with reports in Read-only. Verify that `project_date_conflicts` accepts `baptism_years`. For project_locked, close the other writer. Keep the previous folder and a project backup for rollback.
## Research across a project

* `project_possible_duplicates` compares names, life spans and visible relatives. Check ancestry paths and cycle warnings before considering a merge. The scan retains up to 32 recent people per name key and can miss pairs.
* `project_date_conflicts` distinguishes impossible sequences from uncertain dates. A baptism more than one calendar year after the latest possible birth triggers a warning by default. Set `baptism_years` from 0 to 100 for the current call.
* `project_relationship_audit` checks reciprocal links, family roles, cycles and parental ages.
* `project_missing_data` separates missing given names from missing surnames. It distinguishes a record without a citation from an event without one. A citation alone does not establish accuracy.
* With `--reports`, `source_get` retains ID and title and adds paginated citations, metadata and availability indicators. Extended text requires living-person access. Transcriptions may be clipped. The original document remains unopened.

Check coverage, privacy exclusions and revision before interpreting counts. Hidden relatives can conceal a cycle. Follow next_offset until null and restart if the revision changes.

## Duplicate review in development

An exact name alone scores 32 by default, below the usual minimum of 38. Exact births more than 30 days apart, two disjoint parent pairs and a death interval entirely before the other birth interval reduce the score. When both births are unavailable, a single matching exact baptism date adds 12 points. Exact baptisms more than 30 days apart count against a match for children sharing a parent. These are adjustable clues, never proof of identity. Check the comparison breakdown before merging. Existing review decisions remain stored even when a pair falls below the threshold.

Large People lists search in batches after a short typing pause. Changing the query replaces the pending search. Wait for the final count before selecting a record.

### Working with large projects

Use Cancel in the progress window to stop a calculation. Studio checks for cancellation between batches. Wait for the window to close. Cancelling the initial GEDCOM check leaves the destination uncreated. Once the project has been saved, cancelling its display leaves the file intact. A cancelled list can be reopened from the sidebar. For an Excel preview, run Preview again before saving.

Each revision still contains complete GEDCOM text. Saving a note or moving between revisions with identical data and settings can reuse the previous checks. Keep enough free space for complete revisions and recovery copies.

An impossible death before the same person’s birth cannot establish separate lifetimes. A shared trade and register together incur 1.5 times the name-only penalty without other positive evidence. Candidate lists are bounded. Even with extra indexes for exact dates, some matches may be missed among frequent names.

## Legacy GEDCOM files

On the start screen choose **Import with encoding…** if a name looks wrong. Compare the sample with a known spelling. Confirm only if the proposed CHAR declaration matches the source bytes. To undo the choice import the original again into a new project. ANSI, CP1252 and WINDOWS-1252 mean Windows-1252 here. With no declaration Studio tries strict UTF-8 first. It also reads ASCII, GEDCOM ANSEL and BOM-marked UTF-8 or UTF-16. A BOM takes precedence. Orphan accents and unrepresentable edits are rejected. Keep obsolete ANSEL mid-line letters on their original lines. No automatic conversion to UTF-8 occurs. Do not select Windows-1252 for IBMPC without verifying the bytes. The Master Genealogist exports vary. Check names and places before editing.
