# Domain Model

- `ReleaseManifest`: canonical release definition with artifacts, compatibility matrix, rollout channels, changelog, lineage, decisions, and provenance metadata plus an optional metadata bag.
- `ReleaseStatus`: `draft`, `validated`, `promoted`, and `rolled_back` are the allowed lifecycle states tracked on the manifest; `ManifestService` flips a record to `validated`, and `RolloutService` promotes records only after revalidation.
- `ArtifactRecord`: artifact identity with `ArtifactTarget`, checksum, metadata, and UTC timestamps so compatibility validators can inspect targets. Metadata is an extension bag and must never duplicate the canonical fields (`id`, `name`, `version`, `target`, `checksum`, or `created_at`).
- `CompatibilityMatrix` / `CompatibilityRule`: describes allowed transitions between artifact targets and is validated against the manifest’s actual artifacts.
- `RolloutChannel`: named channel with a percentage guardrail, unique per channel, tracked status, and attached release.
- `ChangeLogEntry`, `ReleaseLineage`, `ReleaseDecision`, `ReleaseProvenance`: capture deterministic release history, parent/child chains, promotion decisions, and build provenance so export bundles stay auditable.
- `ReleaseExportBundle`: deterministic snapshot of a manifest for offline sharing.
- `ReleaseValidationResult`: structured validation outcome used by services before storing/managing releases.
