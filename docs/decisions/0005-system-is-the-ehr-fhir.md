# 0005: The system is the EHR, stored as FHIR R4

- **Status:** accepted
- **Date:** 2026-12-21
- **Deciders:** Sabkat Desh

## Context
- The partner hospital is paper-based, so there is no EHR to integrate with.
- The founder still needs to show EHR/interoperability skill to investors, reviewers and hospitals.

## Decision
- The system keeps its own patient records, structured as **FHIR R4** resources on HAPI FHIR or Medplum. The resources are Patient, Encounter, Observation, Condition, ServiceRequest, MedicationRequest, CarePlan, EpisodeOfCare, Composition, Provenance and AuditEvent.
- Interoperability is proven by a public-sandbox demo: a FHIR API, a SMART on FHIR app, and CDS Hooks (`patient-view`, `order-sign`).
- Access control uses Keycloak with 4 roles, care-team rules, break-the-glass, and an immutable audit log.

## Consequences
- The data model follows FHIR from the start. Retrofitting it later is expensive.
- Printing is a first-class feature, because the rest of the hospital stays on paper.
