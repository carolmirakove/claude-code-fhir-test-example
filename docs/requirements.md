# Requirements: MedicationRequest Search & Retrieval

**Product area:** Clinical data access — Medication Requests
**Endpoint under test:** `GET https://hapi.fhir.org/resource?serverId=home_r4&pretty=false&_summary=&resource=MedicationRequest`
(HAPI FHIR test-server UI's resource-browse view over the underlying FHIR R4 REST search endpoint `GET [base]/MedicationRequest`, against the public `home_r4` reference server)
**Author:** Product Management
**Status:** Draft — input to test planning
**Audience:** QA/SDET, engineering, security review

---

## 1. Background & purpose

Clinicians, pharmacy systems, and downstream integrations need to look up a patient's medication orders (`MedicationRequest` resources) through a standards-based FHIR API. This document describes the product-level requirements for **searching, retrieving, and paging through MedicationRequest records** via the endpoint above, so that a test plan can be derived from it. This is a reference/demo integration (HAPI FHIR public test server), but requirements are written as if this were a production clinical data endpoint, since the same access pattern will eventually front real patient data.

This is a **requirements document, not a design spec** — it describes desired behavior and constraints from a product/user standpoint, not implementation details.

## 2. Goals

- Allow authorized clients to search for `MedicationRequest` resources by common clinical parameters (patient, status, medication, date authored, etc.).
- Return results in valid FHIR R4 `Bundle` (searchset) format, consistent with the FHIR spec, so any FHIR-conformant client can consume them.
- Support pagination for large result sets without requiring the client to know result size up front.
- Support response-shaping parameters (`_summary`, `_elements`, `_count`, `pretty`) so clients can control payload size/verbosity.
- Protect patient medication data (PHI) in transit and at the API boundary, consistent with HIPAA obligations, even though this instance runs against a public de-identified test server.

## 3. Non-goals

- Creating, updating, or deleting `MedicationRequest` resources (write operations) — this requirement set is **read/search only**.
- Clinical decision support (e.g., drug interaction checking, dosage validation) — out of scope.
- A custom UI for browsing results — the "product" here is the API/search contract, not a rendered page.
- Bulk/async export (FHIR Bulk Data `$export`) — not covered.
- Performance/capacity guarantees under concurrent load — see §6.

## 4. Users & use cases

| User | Use case |
|---|---|
| EHR-integrated pharmacy system | Pull active medication orders for a patient before dispensing |
| Clinician-facing app | Display a patient's medication history/timeline |
| Care-coordination platform | Reconcile medication lists across care settings |
| QA/interoperability engineer | Validate FHIR conformance of a candidate server |
| Auditor / compliance reviewer | Confirm PHI access is authorized and logged |

## 5. Functional requirements

### 5.1 Search & filtering
- FR-1: The endpoint MUST support searching `MedicationRequest` by `patient`/`subject` reference.
- FR-2: The endpoint MUST support filtering by `status` (e.g., `active`, `completed`, `cancelled`, `stopped`, `draft`, `entered-in-error`, `unknown`).
- FR-3: The endpoint MUST support filtering by `intent` (`order`, `plan`, `proposal`, etc.).
- FR-4: The endpoint SHOULD support filtering by medication code (`code`) and/or by `authoredon` date or date range.
- FR-5: The endpoint MUST support combining multiple search parameters in a single request (AND semantics per FHIR spec).
- FR-6: Searches with no matching results MUST return a valid empty `Bundle` (not an error).
- FR-7: Searches with unsupported/unknown parameters MUST behave predictably per FHIR spec (either ignored with a warning `OperationOutcome` or rejected, consistently documented).

### 5.2 Response shape & content
- FR-8: Responses MUST be a valid FHIR R4 `Bundle` of type `searchset`.
- FR-9: Each entry MUST contain a spec-conformant `MedicationRequest` resource including, at minimum: `id`, `status`, `intent`, `medication[x]`, `subject`.
- FR-10: The endpoint MUST honor `_summary` (`true`, `false`, `text`, `data`, `count`) to control payload verbosity.
- FR-11: The endpoint MUST honor `_elements` to return only requested fields, where supported.
- FR-12: The endpoint MUST honor `pretty` to control whitespace/formatting of the JSON (or XML) response.
- FR-13: The endpoint MUST support both JSON and XML representations per the FHIR content-negotiation spec (`_format` / `Accept` header), if the underlying server advertises both.

### 5.3 Pagination
- FR-14: The endpoint MUST support `_count` to bound page size.
- FR-15: Result bundles exceeding one page MUST include a `next` (and, where applicable, `previous`/`self`) navigation link.
- FR-16: Following `next` links repeatedly MUST eventually terminate (no infinite loop, no duplicate/missing records across pages under a stable dataset).
- FR-17: The `self` link MUST reflect the effective query (including server-applied defaults), so a client can reproduce or share it.

### 5.4 Ordering
- FR-18: Where the server supports `_sort` (e.g., by `authoredon`/`date`, `status`), results MUST be returned in the requested order.
- FR-19: In the absence of an explicit sort, ordering MUST be stable/deterministic across repeated identical requests against unchanged data (no unexplained reordering).

### 5.5 Multi-server/instance routing
- FR-20: The `serverId` parameter MUST correctly scope the query to the intended backing FHIR server (e.g., `home_r4`), never mixing results from another configured server instance.

## 6. Non-functional requirements

### 6.1 Performance (functional correctness of performance-sensitive features)
- NFR-1: Search results MUST reflect correct use of server-side indexing — i.e., indexed search parameters (e.g., `patient`, `status`) return correct, complete result sets, not just "fast" ones.
- NFR-2: Sorting (`_sort`) MUST be correctly and consistently applied when requested, including with pagination (order preserved across pages).
- NFR-3: Response latency for a single, indexed, reasonably-scoped query (e.g., by `patient` + `status`) should be low enough for interactive clinical use (target: sub-second for typical page sizes at reference-server data volumes). This is a functional/UX correctness check on a single request, **not** a load or capacity test.
- **Explicitly out of scope:** load testing, stress testing, concurrency/throughput benchmarking, and capacity planning are **not** covered by this requirements doc or the resulting test plan. Any performance testing here is limited to functional correctness of performance-related features (indexing, sorting, pagination) under normal, single-client conditions.

### 6.2 Security & privacy
- NFR-4: All traffic MUST be served over TLS; no PHI transmitted in cleartext.
- NFR-5: Access to `MedicationRequest` data MUST be subject to authentication and authorization consistent with the deployment's access-control model; a production deployment of this pattern must not expose PHI to unauthenticated callers.
- NFR-6: The system MUST NOT leak PHI or internal implementation details (stack traces, server paths, dependency versions) in error responses.
- NFR-7: Access to PHI-bearing resources MUST be auditable (who accessed what, when) to support HIPAA accounting-of-disclosures obligations.
- NFR-8: The endpoint's dependencies and runtime MUST be free of known-exploitable vulnerabilities appropriate to its exposure (public internet-facing API).
- NFR-9: The system's behavior under malformed, oversized, or adversarial input MUST be safe and predictable (no crashes, no resource exhaustion, no undefined state).

### 6.3 Standards conformance
- NFR-10: Behavior MUST conform to HL7 FHIR R4 for the `MedicationRequest` resource and its defined search parameters.

## 7. Constraints & assumptions

- The reference implementation under test is the public HAPI FHIR `home_r4` test server, which contains synthetic (non-real-patient) data — but the requirements are written to the standard a production PHI-handling deployment of this endpoint would need to meet, since this pipeline is meant to generalize to that case.
- The server is shared/public and may have data added/removed by other users at any time; tests should account for this rather than assuming a fixed dataset.
- No custom authentication is enforced by the public reference server today; security requirements/tests describe the target-state contract for a production deployment fronting real PHI, and should be flagged accordingly where the reference server doesn't yet enforce them.

## 8. Open questions (flag, don't guess)

- What is the intended production authN/authZ model (OAuth2/SMART-on-FHIR scopes, API keys, mTLS)? Assumed SMART-on-FHIR-style bearer tokens for test-case design; confirm before Priority-1 security tests are treated as pass/fail gates against production.
- Which search parameters beyond `patient`/`subject`, `status`, `intent`, `code`, `authoredon` are considered "must support" vs. "nice to have"?
- Is XML representation actually required for any real client, or is JSON-only acceptable going forward?
- What is the target production data volume (patients × medication requests) for performance/indexing correctness testing to be representative?
