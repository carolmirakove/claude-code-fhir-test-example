"""docs/test-plan.md §3.1 Search & filtering (end-to-end)."""
import pytest


@pytest.mark.e2e  # pyright: ignore[reportArgumentType]
def test_srch_10_search_then_narrow_to_active_orders_is_consistent(fhir_get, active_patient_reference):
    """
    SRCH-10 (End-to-end, P2): clinician workflow — search a patient's full
    MedicationRequest list, then narrow to active orders, and confirm the
    two calls agree (every active-filtered result also appears, with the
    same status, in the unfiltered per-patient list).
    """
    patient = active_patient_reference

    all_requests = fhir_get("/MedicationRequest", {"patient": patient, "_count": 50})
    active_requests = fhir_get("/MedicationRequest", {"patient": patient, "status": "active", "_count": 50})

    all_by_id = {entry["resource"]["id"]: entry["resource"] for entry in all_requests.get("entry", [])}
    active_entries = active_requests.get("entry", [])
    assert len(active_entries) >= 1, "expected the discovered patient to have at least one active order"

    for entry in active_entries:
        resource = entry["resource"]
        assert resource["status"] == "active"
        assert resource["id"] in all_by_id, (
            f"MedicationRequest/{resource['id']} returned by the status=active-filtered "
            f"call is missing from the unfiltered per-patient search"
        )
        assert all_by_id[resource["id"]]["status"] == "active"
