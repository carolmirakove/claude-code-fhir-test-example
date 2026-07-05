"""docs/test-plan.md §3.1 Search & filtering."""
import pytest


@pytest.mark.integration  # pyright: ignore[reportArgumentType]
def test_srch_01_search_by_patient_returns_only_that_patients_requests(fhir_get, any_patient_reference):
    """SRCH-01 (Integration, P1): search by patient/subject reference returns only that patient's MedicationRequests."""
    bundle = fhir_get("/MedicationRequest", {"patient": any_patient_reference, "_count": 50})

    entries = bundle.get("entry", [])
    assert len(entries) >= 1, "expected at least one MedicationRequest for the discovered patient"

    for entry in entries:
        subject_ref = entry["resource"]["subject"]["reference"]
        assert subject_ref == any_patient_reference, (
            f"result for a different patient ({subject_ref}) leaked into a "
            f"patient-scoped search for {any_patient_reference}"
        )


@pytest.mark.integration  # pyright: ignore[reportArgumentType]
def test_srch_02_filter_by_status_active_returns_only_active(fhir_get):
    """SRCH-02 (Integration, P1): filter by status=active returns only active requests."""
    bundle = fhir_get("/MedicationRequest", {"status": "active", "_count": 50})

    entries = bundle.get("entry", [])
    assert len(entries) >= 1, "expected at least one active MedicationRequest on the server"

    for entry in entries:
        status = entry["resource"]["status"]
        assert status == "active", f"non-active resource (status={status}) returned by status=active filter"
