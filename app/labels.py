"""Shared message keys for the report and UI layers."""
severity = [
    'presentation.error',
    'presentation.warning',
    'presentation.missing_information',
    'presentation.information',
]

states = [
    "Open",
    'presentation.reviewed',
    'presentation.accepted_exception',
    'presentation.resolved',
]

events = dict(
    BIRT='assistant.birth',
    BAPM='assistant.baptism',
    CHR='presentation.christening',
    DEAT='assistant.death',
    BURI='assistant.burial',
    MARR='assistant.marriage',
    DIV='presentation.divorce',
    OCCU='discoveries.occupation',
    RESI='graph.residence',
    EVEN='presentation.other_event',
    EMIG='presentation.emigration',
    IMMI='presentation.immigration',
    ADOP='presentation.adoption',
    CENS='presentation.census',
    ENGA='presentation.engagement',
    MARS='presentation.marriage_settlement',
    MARB='presentation.marriage_banns',
    ANUL='presentation.annulment',
    CREM='presentation.cremation',
    GRAD='presentation.graduation',
    NATU='presentation.naturalization',
)

pedigrees = {
    "": 'presentation.unspecified',
    "BIRTH": 'presentation.biological',
    "ADOPTED": 'presentation.adopted',
    "FOSTER": 'presentation.foster',
    "SEALING": 'presentation.sealing',
    "OTHER": 'forms.other',
}

explanations = {
    "Repeated family link": 'presentation.the_same_person_and_role_are_linked',
    "Similar families": 'presentation.two_families_have_the_same_partners_check',
    "Parent born later": 'presentation.the_recorded_parent_was_born_after_the',
    "Young parent": 'presentation.the_parent_appears_younger_than_the_minimum',
    "Maternal age": 'presentation.the_mother_appears_older_than_the_limit',
    "Birth after parental death": 'presentation.the_child_was_born_after_the_recorded',
    "Born after death": 'presentation.the_birth_comes_after_the_recorded_death',
    "Burial before death": 'presentation.the_burial_predates_the_recorded_death_check',
    "High age": 'presentation.the_recorded_lifespan_exceeds_the_age_limit',
    "Marriage before birth": 'presentation.a_partner_appears_to_have_married_before',
    "Marriage after death": 'presentation.a_partner_appears_to_have_died_before',
    "Young spouse": 'presentation.a_partner_is_younger_than_the_marriage',
    "Divorce before marriage": 'presentation.the_recorded_divorce_is_earlier_than_the',
    "Possible duplicate": 'presentation.these_names_and_available_birth_dates_are',
    "No citation": 'presentation.there_is_no_source_linked_to_this',
    "Missing name": 'presentation.there_is_no_recorded_name_check_the',
    "Conflicting dates": 'presentation.separate_entries_for_the_same_event_have',
    "Conflicting roles": 'presentation.a_person_appears_twice_or_more_than',
    "Ancestry cycle": 'presentation.the_chain_of_parents_leads_back_to',
    "Missing reciprocal link": 'presentation.the_relationship_is_listed_on_one_side',
    "Duplicate ID": 'presentation.several_entries_share_one_reference_related_information',
    "Invalid or ambiguous reference": 'presentation.a_link_has_no_unique_destination_of',
    "Empty reference": 'presentation.a_link_was_left_empty_check_whether',
    "Expected pointer": 'presentation.a_relationship_is_missing_a_valid_link',
    "Check date or calendar manually": 'presentation.this_date_could_not_be_compared_reliably',
    "Structure": 'presentation.the_file_contains_an_incorrectly_arranged_line',
    "Missing HEAD": 'presentation.the_file_has_no_opening_information_check',
    "Missing TRLR": 'presentation.the_file_may_be_incomplete_because_its',
    "Missing ID": 'presentation.this_entry_has_no_unique_reference_for',
    "Check version": 'presentation.the_file_version_is_missing_or_unsupported',
}

titles = {
    "Parent born later": 'presentation.parent_born_after_child',
    "Missing HEAD": 'presentation.missing_file_header',
    "Missing TRLR": 'presentation.missing_file_ending',
    "Missing ID": 'presentation.unidentified_entry',
    "Duplicate ID": 'presentation.shared_reference',
    "Expected pointer": 'presentation.broken_family_link',
    "Structure": 'presentation.file_layout_issue',
    "No citation": 'presentation.missing_source',
    "Missing reciprocal link": 'presentation.one_sided_family_link',
}
