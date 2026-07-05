"""docs/test-plan.md §3.2 Response shape & content."""
import pytest

REQUIRED_ELEMENTS = ("id", "status", "intent", "subject")
MEDICATION_CHOICE_ELEMENTS = ("medicationCodeableConcept", "medicationReference")


@pytest.mark.integration  # pyright: ignore[reportArgumentType]
def test_resp_01_response_is_valid_searchset_bundle(fhir_get):
    """RESP-01 (Integration, P1): response is a valid FHIR R4 Bundle of type searchset."""
    bundle = fhir_get("/MedicationRequest", {"_count": 5})

    assert bundle["resourceType"] == "Bundle"
    assert bundle["type"] == "searchset"
    assert "id" in bundle
    assert isinstance(bundle.get("entry", []), list)

    link_relations = {link["relation"] for link in bundle.get("link", [])}
    assert "self" in link_relations, "searchset Bundle must include a self link"


@pytest.mark.integration  # pyright: ignore[reportArgumentType]
def test_resp_02_entries_contain_required_elements(fhir_get):
    """RESP-02 (Integration, P1): each entry contains id, status, intent, medication[x], subject.

    Known failing as of 2026-07-05: MedicationRequest/131286869 on the public
    home_r4 sandbox has no medication[x] element, violating the FHIR R4
    1..1 cardinality. Left failing intentionally as an accurate signal rather
    than loosened to pass. Tracked in DEFECT-1042.
    """
    bundle = fhir_get("/MedicationRequest", {"_count": 20})
    entries = bundle.get("entry", [])
    assert len(entries) >= 1, "expected at least one MedicationRequest to validate required elements"

    for entry in entries:
        resource = entry["resource"]
        assert resource["resourceType"] == "MedicationRequest"

        for element in REQUIRED_ELEMENTS:
            assert element in resource, (
                f"MedicationRequest/{resource.get('id')} missing required element '{element}'"
            )

        assert any(el in resource for el in MEDICATION_CHOICE_ELEMENTS), (
            f"MedicationRequest/{resource.get('id')} missing medication[x] "
            f"(expected one of {MEDICATION_CHOICE_ELEMENTS})"
        )
