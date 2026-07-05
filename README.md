# claude-code-fhir-test-example

## Summary

This repo is a demonstration of AI-assisted engineering using Claude Code: starting from nothing but a target API endpoint, it walks through producing a product requirements document, a prioritized test plan, and a working (partial) automated test suite for an open-source, publicly hosted FHIR API — the [HAPI FHIR](https://hapi.fhir.org/) `home_r4` reference server's `MedicationRequest` search endpoint.

The `.claude/` directory was an input to this work, not an output of it: `CLAUDE.md` and the subagent definitions in `.claude/agents/` describe the intended model-tiering approach (judgment-heavy stages on Sonnet, high-volume factual lookups on Haiku), and `.claude/skills/fhir-test-pipeline/SKILL.md` describes the intended plan → prioritize → implement pipeline and its conventions (test typing, priority tiers, traceability). Those documents shaped how the requirements doc, test plan, and tests below were produced.

## Project structure

- `docs/requirements.md` — the feature requirements doc under test
- `docs/test-plan.md` — the test plan derived from the requirements doc
- `tests/unit/`, `tests/integration/`, `tests/e2e/` — implemented test cases, organized by type
- `.claude/agents/` — subagent definitions describing this pipeline's intended roles
- `.claude/skills/fhir-test-pipeline/` — the skill describing the intended full workflow

## Requirements

`docs/requirements.md` was produced from a prompt asking for a requirements document, written from a product-manager perspective, for the features served by the HAPI FHIR `MedicationRequest` search endpoint — kept high-level, with the explicit purpose of serving as input to a test plan (rather than a full product spec).

## Test plan

`docs/test-plan.md` was produced from a prompt asking for a test plan based on the requirements doc, including:
- Explicit scope (features in and out of scope), with load testing explicitly called out as **out of scope** while functional test cases for performance-sensitive features (indexing, sorting) are in scope
- Test cases organized into tables by product feature
- Test cases for HIPAA compliance and for security per the [OWASP Top 10:2025](https://owasp.org/Top10/2025/) (A01–A10), cited as inputs alongside the requirements doc
- A **Type** column per test case (unit / integration / end-to-end)
- A **Priority** column per test case (Priority 1: must execute; Priority 2: should execute, with the risk of deferring cited; Priority 3: low risk, where risk to the customer experience is negligible)

## Tests

The automated tests under `tests/` were produced from a prompt to set up `pytest` and a `.venv`, then implement a subset of the test plan's Priority 1 cases: SRCH-01, SRCH-02, SRCH-10, RESP-01, RESP-02.

**This repo does not implement the full test plan.** Only a handful of Priority 1 cases are implemented, purely to demonstrate the pipeline end-to-end (requirements → test plan → runnable tests). The remaining Priority 1/2/3 cases in `docs/test-plan.md` are documented but intentionally left unimplemented.

## Workflow

This project follows the `fhir-test-pipeline` skill (see `.claude/skills/fhir-test-pipeline/SKILL.md`) to go from requirements doc to implemented tests in stages: plan → prioritize → implement → (as-needed) spec lookup.

## Subagents

| Agent | Purpose | Model |
|---|---|---|
| `test-planner` | Drafts test cases from requirements, classifies by type | Sonnet |
| `test-prioritizer` | Assigns priority tiers by risk/coverage value | Sonnet |
| `test-implementer` | Implements priority-01 test code | Sonnet |
| `spec-lookup` | Fast FHIR spec/field lookups | Haiku |

Model tiering is deliberate: planning and prioritization require judgment and stay on Sonnet; high-volume factual lookups against the FHIR spec are routed to Haiku to avoid paying reasoning-model prices for simple reference queries.

## Scope

- Implementation is limited to **API-level tests** (unit, integration, end-to-end against REST endpoints). UI test automation is explicitly out of scope for this project.
- Only a subset of priority-01 test cases is implemented, for demonstration. Remaining priority-01 cases and all priority-02/03 cases remain documented in the test plan but unimplemented, by design.

## Conventions

- Test framework: Python/pytest for API and integration tests
- Each implemented test references its originating test-plan ID in a docstring, for traceability
- Test plan and prioritization tables live in `docs/test-plan.md` and should be regenerated (not hand-edited) when requirements change
