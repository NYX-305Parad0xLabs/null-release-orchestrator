# Architecture

`null-release-orchestrator` keeps release manifests, artifact metadata, channels, lineage, and provenance durable in SQLite while validation/rollout services enforce a deterministic lifecycle.

- `release_orchestrator/services/manifest.py` runs the manifest validator stack (extended with reserved metadata checks), marks the manifest as `validated`, and persists the record once compatibility and provenance both pass.
- `release_orchestrator/services/rollout.py` depends on `ManifestService` so every promotion re-runs the same manifest + compatibility validation; promotions remain deterministic because the service records a `ReleaseDecision`, updates the status, and never skips compatibility rules.
- `release_orchestrator/services/compatibility.py`, `lineage.py`, and `provenance.py` keep their own responsibilities focused: compatibility rules must align with real artifact targets, lineage always deduplicates and appends the release id, and provenance timestamps remain UTC so exports carry reproducible traces.
- `release_orchestrator/api/app.py` wires FastAPI endpoints for releases, artifacts, channels, compatibility, lineage, exports, and explicit validate/promote workflows while gating the sample `seed_demo` only behind `NULL_RELEASE_ORCHESTRATOR_DEMO` so production-like runners stay clean.
- `ReleaseExportBundle` holds deterministic snapshots of release manifests plus UTC `exported_at` timestamps that are stored in SQLite for later inspection.
