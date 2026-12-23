# Synthetic session

Use the [fictional family](../cli/examples/family.ged). Import it once into a new synthetic project. Tool names below are followed by their argument objects.

~~~text
project_info {}
person_search {"query":"Zoe Hart","limit":5}
person_get {"id":"@A@"}
family_search {"id":"@A@"}
family_get {"id":"@F@"}
person_relationships {"id":"@A@","role":"parent","depth":2}
person_sources {"id":"@A@"}
research_context {"id":"@A@","objective":"Father","depth":2}
person_possible_duplicates {"id":"@A@"}
validate_project {"id":"@A@"}
discovery_list {"id":"@A@"}
~~~

An empty result can reflect privacy or missing data. With --reports try source_get with {"id":"@S@"}. For a historical variant try person_search with {"query":"Aegidius Vink","fuzzy":0.86}. Compare different_dates and differing_event_dates, then inspect reported_conflicts if authorized. Two candidate death dates such as 1764 and 1784 demand independent register checks. Neither the name match nor a catalog link proves identity.

Use [validate.json](validate.json) as the arguments to research_validate_submission. A quote absent from the source returns an issue at $.claim.quote with code excerpt. Copy the exact passage from evidence.text. A date like yesterday returns code date. Supply YYYY-MM-DD. For an authorized test with --submit, take [submit.json](submit.json), replace revision 1 with the revision just validated and call research_submit once. Read discovery_list, then discovery_get with the new ID when reports are enabled. The pending proposal should add no person. Do not retry on duplicate_submission. If project_locked, wait for the writer to finish and read project_info again before validating.
