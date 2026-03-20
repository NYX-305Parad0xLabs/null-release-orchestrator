# Lifecycle

1. Submit POST `/api/releases` with a manifest that includes artifacts, compatibility, channels, changelog, lineage, and provenance. `ManifestService` runs `ManifestValidator` + `CompatibilityService`, marks the stored record as `validated`, and keeps lineage/provenance in sync before persisting.
2. POST `/api/releases/{release_id}/validate` to re-run the same validation stack and surface compatibility/metadata errors against the persisted manifest.
3. Assign channels via POST `/api/channels` (unique channel ids, total percentage <= 100) before promotion.
4. Promote via POST `/api/releases/{release_id}/promote`; `RolloutService` revalidates along the full path, sets the status to `promoted`, and records a `ReleaseDecision` for auditing.
5. GET `/api/artifacts`, `/api/channels`, `/api/compatibility/{release_id}`, `/api/lineage/{release_id}`, and export endpoints to inspect deterministic state and exports.
6. The startup seeder (`services/seed.py`) now runs only when the process sees `NULL_RELEASE_ORCHESTRATOR_DEMO=1`, making the demo release an opt-in, inspectable shortcut rather than a default production behavior.
