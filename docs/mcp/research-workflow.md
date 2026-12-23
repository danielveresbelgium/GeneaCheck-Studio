# From question to human decision

1. Confirm project_info and identify the target with person_search. Verify dates, places, families and source links with the user. Ask for clarification if ambiguous.
2. Use research_context with a focused objective. Separate gaps, potential duplicates and conflicting dates. Check existing discovery_list and permitted reports before starting.
3. Investigate with independently authorized research tools. This server cannot browse. Record archive, collection, entry, page, access status, date and what you actually saw. A catalog, index and original scan are different sources.
4. Prepare one [submission](submission.schema.json) per lead. Include target, provider, date, objective, claim and evidence. Set optional model only if voluntarily disclosed. Keep the original reading in evidence.text, an exact excerpt in claim.quote and reasoning in claim.interpretation. Include consulted sources, competing readings, uncertainties and next_steps.
5. Call research_validate_submission. Repair every issue and repeat. Recheck the project if the revision changed. When authorized, submit the same object with the returned revision. Retain the operation ID. Stop on success.
6. Reopen Studio, select Research Discoveries and inspect the pending item. Compare the summary, all consulted records, transcription, provenance and uncertainties. Save research report exports the displayed report as UTF-8 text. Protect exported files separately.
7. Only a human reviewer can verify the evidence, edit or reject, accept and confirm an import preview. Weak evidence may remain ineligible. Acceptance alone does not import anything.

Outcome describes what the researcher reports, for example completed. Evidence grade is the Core assessment and can remain Unverified or Conflicting Evidence. Review status and import status are independent projections of the existing workflow. Legacy rows without an explicit outcome use the existing derived label. The original status field remains available. Submission time is UTC. The research date describes the investigation. Client, agent and model names are self-reported.
