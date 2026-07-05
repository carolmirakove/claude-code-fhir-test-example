---
name: fhir-test-pipeline
description: Use this skill when a requirements document for a FHIR-based feature needs to be turned into a prioritized, implemented test suite. Covers the full pipeline: drafting a test plan from requirements, classifying test cases by type (unit/integration/end-to-end), prioritizing them by risk, and implementing priority-01 cases. Trigger this skill whenever the user provides a requirements doc and asks for a test plan, test cases, or test automation for a FHIR feature or similar API-driven system.
---

# FHIR Test Pipeline

This skill orchestrates a four-stage, AI-assisted test engineering workflow for API-driven features (built and validated against the HAPI FHIR reference server). It demonstrates how to direct Claude Code from a requirements document through to prioritized, automated test implementation.

## When to use this skill

Trigger this skill when:
- A requirements document (or clear feature description) for a FHIR-based or similarly structured RESTful feature is provided
- The user wants a test plan generated, test cases classified by type, prioritized, and/or implemented
- The user references "test plan," "test cases," "priority-01," or asks to automate tests for a documented feature

Do not trigger this skill for ad-hoc bug fixes, exploratory testing with no requirements doc, or UI-only test requests (this pipeline is scoped to API-level testing).

## Pipeline stages

Run these stages in order. Each stage should complete and be reviewable before the next begins — do not skip ahead without the prior stage's output.

### Stage 1: Test planning
Invoke the `test-planner` subagent with the requirements doc as input.
- Output: a Markdown table of test cases (ID | Description | Type | Rationale)
- Each test case must be classified as unit, integration, or end-to-end
- Ambiguous requirements should be flagged, not guessed at

### Stage 2: Prioritization
Invoke the `test-prioritizer` subagent with the Stage 1 output.
- Output: the same table with a Priority column added (priority-01 / priority-02 / priority-03)
- Priority is based on risk, production likelihood, and incremental coverage value

### Stage 3: Implementation
Invoke the `test-implementer` subagent, scoped explicitly to priority-01 cases only.
- Output: working, runnable test code (Python/pytest for API/integration tests) referencing each test case's ID from the plan
- The agent should run the resulting suite and report pass/fail status before finishing

### Stage 4 (as needed): Spec lookups
During any stage, delegate narrow factual questions about the FHIR spec (resource fields, endpoint structure) to the `spec-lookup` subagent rather than answering from memory. Keep these lookups scoped and cheap.

## Model usage notes

- `test-planner` and `test-prioritizer` run on Sonnet — test design and risk judgment benefit from stronger reasoning.
- `test-implementer` runs on Sonnet — reliable code generation matters more here than raw speed.
- `spec-lookup` runs on Haiku — high-volume, low-stakes factual lookups don't need a bigger model.

This tiering keeps the expensive reasoning steps on a capable model while routing repetitive lookups to the cheapest model that can handle them reliably.

## Output conventions

- Test plan tables are saved to `docs/test-plan.md`
- Implemented tests are saved under `tests/` in framework-appropriate structure (e.g., `tests/integration/`, `tests/unit/`)
- Each test case ID from the plan must be traceable to its implementation via docstring or comment reference
