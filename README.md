# null-release-orchestrator

Local-first release coordination for Parad0x. The service validates manifests, enforces compatibility rules, tracks lineage/provenance, and keeps deterministic exports in SQLite so you can inspect release choices without pretending to ship to an actual fleet.

## Getting started

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -e .
python -m uvicorn release_orchestrator.api.app:app --reload
```

Set `NULL_RELEASE_ORCHESTRATOR_DEMO=1` before starting the server if you want to seed the bundled demo; otherwise the instance starts with clean state and you compose releases explicitly.

## Typical workflow

1. POST `/api/releases` with a manifest that provides artifacts, channels, compatibility, changelog, lineage, and provenance metadata. `ManifestService` runs the validator stack, marks the manifest as `validated`, and persists the record.
2. POST `/api/channels` to append additional rollout paths while keeping channel ids unique and the total percentage = 100.
3. POST `/api/releases/{release_id}/validate` whenever you want to re-run validation over the stored manifest. This reprints the same errors the service checked before persisting.
4. POST `/api/releases/{release_id}/promote` after validation succeeds. `RolloutService` revalidates compatibility, updates the status to `promoted`, and records a `ReleaseDecision` for audit.
5. GET `/api/artifacts`, `/api/channels`, `/api/compatibility/{release_id}`, `/api/lineage/{release_id}`, and `/api/export/{release_id}` to examine deterministic state or fetch persisted exports for downstream verification.

Manifest creation aggregates both metadata validation and compatibility rules, so any invalid payload returns a combined error list before the manifest is saved.

## Status semantics

- `draft`: the incoming manifest defaults to `draft` until validation succeeds.
- `validated`: `ManifestService` flips the saved manifest to `validated` once validation passes.
- `promoted`: `RolloutService` revalidates both metadata and compatibility before moving a release to `promoted` and logging the decision.
- `rolled_back`: reserved for future manual remediation steps, but not implemented in this local-first edition.

Exports (`ReleaseExportBundle`) are deterministic snapshots of the manifest + metadata plus a UTC timestamp so downstream consumers can trust the persisted record.

## Limitations

- SQLite is the sole persistence layer; there are no remote services, CI/CD hooks, or deployment gates.
- The app does not ship binaries or execute rollout scripts—everything is modeled locally for inspection.
- Demo seeding is opt-in (`NULL_RELEASE_ORCHESTRATOR_DEMO=1`) so a clean server never exposes sample data unexpectedly.
- Approval, IAM, or production orchestration automation is explicitly out of scope for this repo.

## API highlights

- POST `/api/releases` to persist a validated manifest after artifacts/channels/compatibility/provenance checks.
- POST `/api/releases/{release_id}/validate` and `/api/releases/{release_id}/promote` to re-check and advance a release while recording a `ReleaseDecision`.
- POST `/api/channels` to add rollout channels (unique ids, percentages capped at 100 total).
- GET `/api/artifacts`, `/api/channels`, `/api/compatibility/{release_id}`, `/api/lineage/{release_id}`, `/api/export/{release_id}` to retrieve deterministic state and exports.

## Docs

- docs/ARCHITECTURE.md
- docs/DOMAIN_MODEL.md
- docs/RELEASE_FORMAT.md
- docs/LIFECYCLE.md
- docs/PROVENANCE.md
