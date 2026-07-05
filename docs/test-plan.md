# Test Plan: MedicationRequest Search & Retrieval

**Source requirements:** `docs/requirements.md`
**Endpoint under test:** `GET https://hapi.fhir.org/resource?serverId=home_r4&pretty=false&_summary=&resource=MedicationRequest` (HAPI FHIR `home_r4` R4 test server, `MedicationRequest` search)
**Author:** QA / Test Engineering
**Status:** Draft

---

## 1. Scope

### 1.1 In scope
- Search/filter behavior for `MedicationRequest` (`patient`/`subject`, `status`, `intent`, `code`, `authoredon`, combined parameters, unmatched/unknown parameters)
- Response format conformance (`Bundle` structure, `_summary`, `_elements`, `pretty`, `_format`/`Accept` content negotiation)
- Pagination (`_count`, `next`/`self` links, completeness and termination across pages)
- Sorting (`_sort` correctness and stability, interaction with pagination)
- Multi-server routing via `serverId`
- **Functional correctness** of performance-sensitive features — indexing, sorting, pagination — under normal, single-client conditions (see §1.2 for what this excludes)
- Security test cases mapped to OWASP Top 10:2025 (A01–A10) as applicable to a read-only PHI-adjacent FHIR search API
- HIPAA-relevant control checks: transport security, access control, audit logging, error-message data leakage, minimum-necessary support

### 1.2 Out of scope
- **Load, stress, concurrency, or capacity testing of any kind.** No test in this plan measures behavior under concurrent load, sustained throughput, or scale. Where a test case touches "performance," it validates functional correctness of a performance-related feature (e.g., "does sorting return the right order") under a single client, not speed or capacity under load.
- Write operations on `MedicationRequest` (create/update/delete/patch) — this is a read/search-only surface.
- Any FHIR resource type other than `MedicationRequest`, except as needed to interpret a reference (e.g., confirming a `subject` reference is well-formed).
- UI test automation — there is no rendered application UI in scope; the HAPI test-page is treated as a thin wrapper over the REST search API.
- FHIR Bulk Data `$export` / async operations.
- Clinical decision support (drug interaction checking, dosage validation).
- FHIR versions other than R4.
- Full adversarial penetration testing / exploit development. Security cases here are functional/black-box checks of expected security behavior, not a pentest engagement.
- Third-party client SDK conformance.

### 1.3 Test-level methodology note
The primary system under test is a third-party, publicly hosted FHIR server accessed directly over HTTPS — there is no first-party application code sitting in front of it yet. As a result:
- **Integration** tests dominate: a single API call verified against expected FHIR/HTTP behavior.
- **End-to-end (E2E)** tests cover multi-call workflows (e.g., walking a full pagination sequence, or a multi-step authorize-then-query scenario).
- **Unit** tests apply only to any first-party client-side code this pipeline produces in isolation (e.g., a query-parameter builder, response validator, or pagination-walker helper) exercised against mocked responses, not the live server.

## 2. Priority definitions

| Priority | Meaning | Execution expectation |
|---|---|---|
| **P1 — Must execute** | Core functionality, data-safety, or security/compliance gate. Failure directly and severely impacts data correctness, patient safety, or PHI exposure. | Blocking for release. |
| **P2 — Should execute** | Real, non-negligible impact if broken, but bounded — a workaround exists, the exposure requires an additional precondition, or the failure mode is degraded UX/robustness rather than data corruption or breach. Each P2 case below states the specific risk of deferring it. | Should be scheduled and run before release where feasible; not itself release-blocking. |
| **P3 — Low risk** | Failure has negligible customer-facing impact — cosmetic, informational, or requires an unlikely independent precondition to matter. | Candidate for deferral, reduced frequency, or exploratory-only coverage. |

## 3. Test cases by feature

### 3.1 Search & filtering

| ID | Requirement(s) | Test Case | Type | Priority | Rationale / Risk if Deferred |
|---|---|---|---|---|---|
| SRCH-01 | FR-1 | Search by `patient`/`subject` returns only that patient's `MedicationRequest`s | Integration | P1 | Cross-patient result leakage is a critical clinical-safety and privacy failure. |
| SRCH-02 | FR-2 | Filter by `status=active` returns only active requests | Integration | P1 | Clinicians act on status filters at the point of care; wrong results drive wrong decisions. |
| SRCH-03 | FR-3 | Filter by `intent=order` excludes `proposal`/`plan` entries | Integration | P2 | Deferring risks showing non-actionable proposals as active orders — a real but moderate clinical-confusion risk, not a data-loss/breach risk. |
| SRCH-04 | FR-4 | Filter by medication `code` returns matching requests | Integration | P2 | Less central than patient/status filtering; deferring mainly affects drug-specific reconciliation workflows, which have manual fallbacks. |
| SRCH-05 | FR-4 | `authoredon` date-range filter includes boundary dates correctly, excludes out-of-range (off-by-one check) | Integration | P1 | Date-boundary bugs are a classic silent-failure class that would misstate a patient's medication timeline. |
| SRCH-06 | FR-5 | Combined multi-parameter search (`patient`+`status`+`authoredon`) applies AND semantics correctly | Integration | P1 | Compound queries are a common real usage pattern; wrong AND/OR logic silently returns an incorrect result set with no visible error. |
| SRCH-07 | FR-6 | Search with no matches returns a valid, well-formed empty `Bundle` | Integration | P1 | An empty result is a common real path (new patient, filtered-out order); a malformed response here breaks every client that hits it. |
| SRCH-08 | FR-7 | Unknown/unsupported search parameter handled predictably (ignored + `OperationOutcome`, or rejected) per documented behavior | Integration | P2 | Inconsistent handling confuses integrators but doesn't corrupt any valid query's results. |
| SRCH-09 | FR-5 | Client-side query-parameter builder normalizes/rejects invalid parameter combinations before sending | Unit | P3 | A convenience guard only — the server still enforces correctness independently, so customer-facing risk if this is skipped is negligible. |
| SRCH-10 | FR-1, FR-2 | E2E: search by patient, then narrow to active orders, confirm consistent results across the two calls | End-to-end | P2 | Validates the actual multi-step clinician journey; the individual calls are already covered by SRCH-01/02, so this narrows to interaction-level regressions only. |

### 3.2 Response shape & content

| ID | Requirement(s) | Test Case | Type | Priority | Rationale / Risk if Deferred |
|---|---|---|---|---|---|
| RESP-01 | FR-8 | Response is a valid FHIR R4 `Bundle` of type `searchset` | Integration | P1 | A malformed bundle breaks every downstream FHIR-conformant client, not just this one. |
| RESP-02 | FR-9 | Each entry contains required elements: `id`, `status`, `intent`, `medication[x]`, `subject` | Integration | P1 | Missing required fields breaks both spec conformance and basic clinical usability. |
| RESP-03 | FR-10 | `_summary` = `true`/`false`/`text`/`data`/`count` each return the correctly-shaped payload | Integration | P1 | Clients rely on `_summary` to control payload size on constrained networks/devices; wrong shape breaks parsing. |
| RESP-04 | FR-11 | `_elements` returns only the requested fields | Integration | P2 | Supports bandwidth efficiency and HIPAA minimum-necessary practice, but core reads still work correctly without it. |
| RESP-05 | FR-12 | `pretty=true/false` toggles formatting only, no change to semantic content | Integration | P3 | Purely cosmetic; no data-correctness path is affected. |
| RESP-06 | FR-13 | `_format`/`Accept` content negotiation returns correct JSON vs. XML representation | Integration | P3 | Most real-world clients are JSON-only today; low risk if XML support lags. |
| RESP-07 | FR-10, FR-11 | Malformed/partial `_summary` or `_elements` values degrade gracefully (clear 4xx, not a 500) | Integration | P2 | An unhandled edge input causing a server error affects reliability perception, though it doesn't corrupt valid-request data. |

### 3.3 Pagination

| ID | Requirement(s) | Test Case | Type | Priority | Rationale / Risk if Deferred |
|---|---|---|---|---|---|
| PAGE-01 | FR-14 | `_count` correctly bounds page size | Integration | P1 | Foundational to every other pagination behavior; wrong page size cascades into every downstream check. |
| PAGE-02 | FR-15 | Bundle includes a `next` link when more results exist | Integration | P1 | Without a reliable `next` link, clients silently under-report a patient's medication list. |
| PAGE-03 | FR-16 | Walking all `next` links retrieves the full result set with no duplicates or omissions (stable dataset) | End-to-end | P1 | Duplicate or missing records directly corrupt a clinician's view of a patient's complete medication list — a safety-relevant defect. |
| PAGE-04 | FR-16 | Pagination walk terminates cleanly at the last page (no infinite loop) | End-to-end | P1 | An unterminated pagination loop is a functional dead-end for any automated client. |
| PAGE-05 | FR-17 | `self` link reflects the effective/applied query parameters | Integration | P2 | Affects reproducibility and shareable/debuggable links, not the correctness of the returned data itself. |
| PAGE-06 | FR-14 | `_count=0` and `_count` exceeding server max handled predictably | Integration | P2 | A rare edge input; deferring risks a confusing (not incorrect) response rather than any data-loss condition. |

### 3.4 Sorting

| ID | Requirement(s) | Test Case | Type | Priority | Rationale / Risk if Deferred |
|---|---|---|---|---|---|
| SORT-01 | FR-18 | `_sort=authoredon` (asc/desc) returns correctly ordered results | Integration | P2 | Sort errors affect chronological review of medication history, but the underlying data set is still complete and correct — a display/ordering issue, not a data-integrity one. |
| SORT-02 | FR-18, FR-15 | Sort order is preserved consistently across paginated pages | End-to-end | P2 | A client stitching pages together could see out-of-order records at page boundaries; a client-side re-sort is a viable workaround in the interim. |
| SORT-03 | FR-19 | Default (unspecified) ordering is stable/deterministic across repeated identical queries | Integration | P3 | No functional requirement is violated by a stable-but-arbitrary order; matters mainly for test reproducibility, not end-user impact. |

### 3.5 Multi-server routing

| ID | Requirement(s) | Test Case | Type | Priority | Rationale / Risk if Deferred |
|---|---|---|---|---|---|
| ROUTE-01 | FR-20 | `serverId=home_r4` never mixes results with another configured server instance | Integration | P1 | Cross-server data mixing is a severe correctness failure and, in a real multi-tenant deployment, a data-isolation/privacy breach. |
| ROUTE-02 | FR-20 | Invalid/unknown `serverId` returns a clear error rather than silently falling back to a default server | Integration | P1 | A silent fallback could return an entirely different patient population with no client-visible signal that anything is wrong. |

### 3.6 Performance — functional correctness only (load testing explicitly out of scope, see §1.2)

| ID | Requirement(s) | Test Case | Type | Priority | Rationale / Risk if Deferred |
|---|---|---|---|---|---|
| PERF-01 | NFR-1 | Search on an indexed parameter (`patient`, `status`) returns a complete, correct result set | Integration | P1 | An index that silently omits matching rows is a data-completeness/safety bug, not merely a speed issue. |
| PERF-02 | NFR-1, NFR-2 | Combined sort + pagination returns correct results in correct order at every page boundary | Integration | P2 | Interaction bugs across three features (index, sort, pagination) are less common than single-feature bugs and easy to miss without an explicit combined check, but each feature alone is already covered above. |
| PERF-03 | NFR-3 | Single-request latency for a typical indexed query stays within an interactive-use budget (informational check, single client, no concurrency) | Integration | P3 | Informational only; does not gate correctness and carries no load/concurrency dimension. |

### 3.7 HIPAA compliance

| ID | Requirement(s) | Test Case | Type | Priority | Rationale / Risk if Deferred |
|---|---|---|---|---|---|
| HIPAA-01 | NFR-4 | All requests/responses are served exclusively over TLS; plaintext HTTP is rejected or redirected | Integration | P1 | Cleartext PHI transmission is a direct HIPAA Security Rule transmission-security violation (§164.312(e)). |
| HIPAA-02 | NFR-5 | Unauthenticated requests to PHI-bearing endpoints are rejected in the target production access-control model | Integration | P1 | Unauthenticated PHI access is a critical HIPAA violation and the highest-severity class of finding this plan can surface. |
| HIPAA-03 | NFR-5 | An authenticated caller can retrieve only `MedicationRequest`s within their authorized scope | End-to-end | P1 | Authorization-scope bypass is a PHI breach; this is a must-execute gate per HIPAA access-control and minimum-necessary rules. |
| HIPAA-04 | NFR-7 | Access to `MedicationRequest` data is logged with enough detail (who, what, when) to support accounting-of-disclosures | Integration | P1 | Missing audit trail blocks HIPAA-mandated breach investigation and disclosure-accounting obligations. |
| HIPAA-05 | NFR-6 | Error responses never leak PHI (e.g., another patient's data) or system internals | Integration | P1 | PHI-in-error-message is a known real-world breach vector and a common compliance-audit finding. |
| HIPAA-06 | NFR-7, FR-11 | `_elements`/`_summary` can be used to request only minimum-necessary fields, and the server honors the restriction | Integration | P2 | Supports the minimum-necessary principle but does not by itself constitute a blocking violation if full-record access is already properly access-controlled. |
| HIPAA-07 | NFR-4 | PHI is not retained in any shared/public-facing cache in a way that outlives the authorized session | Integration | P2 | A real but lower-probability exposure path compared to direct API access-control failures. |
| HIPAA-08 | NFR-8 | Data at rest on the backing server is encrypted per HIPAA Security Rule expectations | Integration | P3 | Not directly observable or testable from this API-level test surface against a third-party server; effectively a documentation/vendor-attestation check rather than an executable test with direct customer-facing risk. |

### 3.8 Security — OWASP Top 10:2025

| ID | OWASP Category | Test Case | Type | Priority | Rationale / Risk if Deferred |
|---|---|---|---|---|---|
| SEC-A01-1 | A01:2025 Broken Access Control | Caller cannot retrieve `MedicationRequest`s for a patient outside their authorization scope (IDOR-style: guess/increment patient reference) | Integration | P1 | Classic IDOR against PHI is a severe, must-execute breach scenario. |
| SEC-A01-2 | A01:2025 Broken Access Control | Scope restrictions hold across all parameter combinations, including omitting the `patient` filter entirely | Integration | P1 | A filter-omission bypass would expose the entire dataset to an under-scoped caller — catastrophic if missed. |
| SEC-A02-1 | A02:2025 Security Misconfiguration | Server exposes no verbose debug/stack-trace output, default admin/test endpoints, or directory listings | Integration | P1 | Verbose errors and default endpoints are top reconnaissance vectors for attackers targeting PHI systems. |
| SEC-A02-2 | A02:2025 Security Misconfiguration | Security headers correctly configured (HSTS, appropriate CSP, `X-Content-Type-Options`, non-permissive CORS) | Integration | P2 | Hardens defense-in-depth; absence alone rarely yields immediate PHI exposure on its own. |
| SEC-A03-1 | A03:2025 Software Supply Chain Failures | Server/dependency versions exposed via banners/headers are current and free of publicly known CVEs at test time | Integration | P2 | Exploitability requires a separate active-exploitation step, but an aging/known-vulnerable dependency shouldn't sit unaddressed for long. |
| SEC-A03-2 | A03:2025 Software Supply Chain Failures | No unverified/unpinned third-party script or resource injection is observable in responses | Integration | P3 | Low direct exposure on a pure JSON REST surface; more relevant to a browser-facing UI, which is out of scope here. |
| SEC-A04-1 | A04:2025 Cryptographic Failures | TLS configuration uses only strong protocol versions/ciphers and presents a valid certificate chain | Integration | P1 | Weak TLS on a PHI transport channel is a direct HIPAA transmission-security failure. |
| SEC-A04-2 | A04:2025 Cryptographic Failures | No sensitive identifiers/tokens appear in URLs/query strings where they could leak via logs or referrer headers | Integration | P2 | A real leak vector via server/proxy logs, but it requires a secondary log-access step to become an actual breach. |
| SEC-A05-1 | A05:2025 Injection | Injection payloads (SQL/NoSQL/OS-command) in `patient`, `code`, `_sort`, etc. are safely rejected/escaped with no sign of execution | Integration | P1 | Successful injection against a PHI datastore is a worst-case breach/integrity scenario. |
| SEC-A05-2 | A05:2025 Injection | Malformed FHIR search syntax (invalid modifiers, chained-parameter abuse) does not trigger unexpected query behavior or server errors | Integration | P2 | Most likely to surface as a crash/robustness issue rather than silent data exposure, but shouldn't be left unchecked indefinitely. |
| SEC-A06-1 | A06:2025 Insecure Design | No way exists to enumerate all patients' `MedicationRequest`s without a valid, scoped `patient`/`subject` reference | Integration | P1 | A design gap allowing full-dataset enumeration is equivalent to a mass PHI breach. |
| SEC-A06-2 | A06:2025 Insecure Design | Rate limiting/abuse-prevention exists for repeated search attempts against PHI endpoints | Integration | P2 | Raises attacker cost over time rather than preventing a single-request breach; SEC-A01 checks are the higher-severity gate. |
| SEC-A07-1 | A07:2025 Authentication Failures | Expired, malformed, or revoked credentials/tokens are rejected on every request, with no replay accepted | Integration | P1 | Accepting invalid or expired credentials is a direct authentication bypass onto PHI. |
| SEC-A07-2 | A07:2025 Authentication Failures | Brute-force/credential-stuffing attempts against the auth layer are throttled or detected | Integration | P2 | Raises attacker cost; a single successful bypass (SEC-A07-1) remains the higher-severity, must-execute gate. |
| SEC-A08-1 | A08:2025 Software or Data Integrity Failures | Responses cannot be tampered with in transit undetected (TLS integrity); no untrusted/unsigned payload is deserialized on this read-only path | Integration | P2 | This endpoint is read-only, which bounds the blast radius of an integrity failure relative to a write-capable API, but it's still worth confirming before go-live. |
| SEC-A08-2 | A08:2025 Software or Data Integrity Failures | CI/CD or deployment artifacts for the service are verifiable/signed, where observable | Integration | P3 | Not observable from the API surface itself; effectively a process/documentation check with negligible direct customer-facing risk from this vantage point. |
| SEC-A09-1 | A09:2025 Security Logging and Alerting Failures | Failed authorization/authentication attempts against PHI endpoints generate a log/alert-worthy event | Integration | P1 | Without this, a real breach attempt goes undetected, defeating incident-response obligations. |
| SEC-A09-2 | A09:2025 Security Logging and Alerting Failures | Logs capture enough context (timestamp, caller identity, resource, outcome) to reconstruct an access event during investigation | Integration | P1 | Overlaps HIPAA-04; a must-execute gate since it serves both security and compliance obligations. |
| SEC-A10-1 | A10:2025 Mishandling of Exceptional Conditions | Oversized, deeply nested, or malformed request payloads/parameters are rejected cleanly (no crash, no resource exhaustion, no stack-trace leak) | Integration | P1 | An unhandled exceptional condition that crashes or leaks internals on a PHI service is high-severity by definition of this category. |
| SEC-A10-2 | A10:2025 Mishandling of Exceptional Conditions | A couple of simultaneous, conflicting requests (not a load test) do not leave the API in an inconsistent/undefined state | Integration | P2 | An edge-case robustness concern; normal single-client use is unaffected, so near-term customer-facing risk is moderate rather than critical. |

## 4. Priority summary

| Priority | Count | Note |
|---|---|---|
| P1 — Must execute | 30 | Core search/response/pagination correctness, routing isolation, and every PHI/access-control/injection/logging gate. |
| P2 — Should execute | 21 | Secondary filters, ordering, cache/log hygiene, defense-in-depth headers, and interaction-level edge cases — each with a stated bounded risk above. |
| P3 — Low risk | 8 | Cosmetic formatting, XML support, informational latency, and checks not independently observable from this API-level test surface. |
| **Total** | **59** | |

## 5. Open items carried from requirements
- Priority/pass-fail treatment of HIPAA-02 and the authentication-related security cases (SEC-A07-*) depends on confirming the target production authN/authZ model (see requirements §8); until confirmed, these are executed against the assumed SMART-on-FHIR-style bearer-token model and should be re-validated once the real model is confirmed.
- Representative data-volume assumptions for PERF-01/PERF-02 should be revisited once a target production data volume is confirmed (requirements §8).
