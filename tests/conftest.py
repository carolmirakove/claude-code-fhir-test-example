"""Shared fixtures for tests against the HAPI FHIR R4 reference server (home_r4).

The server is public and shared, so its dataset can change between runs.
Fixtures discover suitable data at test time rather than hardcoding
resource/patient IDs, per docs/requirements.md §7.
"""
import pytest
import requests

BASE_URL = "https://hapi.fhir.org/baseR4"
REQUEST_TIMEOUT = 15


@pytest.fixture(scope="session")
def api_session():
    session = requests.Session()
    session.headers.update({"Accept": "application/fhir+json"})
    yield session
    session.close()


@pytest.fixture(scope="session")
def fhir_get(api_session):
    """Callable fixture: fhir_get(path, params) -> parsed FHIR response JSON."""

    def _get(path, params=None):
        response = api_session.get(f"{BASE_URL}{path}", params=params, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        return response.json()

    return _get


@pytest.fixture(scope="session")
def any_patient_reference(fhir_get):
    """A patient reference known to have at least one MedicationRequest."""
    bundle = fhir_get("/MedicationRequest", {"_count": 20})
    for entry in bundle.get("entry", []):
        ref = entry["resource"].get("subject", {}).get("reference")
        if ref:
            return ref
    pytest.skip("No MedicationRequest with a subject reference found on the server")


@pytest.fixture(scope="session")
def active_patient_reference(fhir_get):
    """A patient reference known to have at least one 'active' MedicationRequest."""
    bundle = fhir_get("/MedicationRequest", {"status": "active", "_count": 20})
    for entry in bundle.get("entry", []):
        ref = entry["resource"].get("subject", {}).get("reference")
        if ref:
            return ref
    pytest.skip("No active MedicationRequest found on the server")
