# Release Format

Manifests are JSON/YAML documents describing:

1. Artifacts with names, versions, `ArtifactTarget`, and checksums so the validator can ensure metadata completeness.
2. A `CompatibilityMatrix` containing condition/allowed pairs that map to real artifact targets.
3. Rollout channels with percentages (0-100) and unique ids for deterministic coverage.
4. Changelog entries describing release updates.
5. `ReleaseLineage` linking to parent releases plus the resulting chain for audit.
6. `ReleaseProvenance` capturing commit, builder, environment, and timestamp metadata.

The validator enforces artifact uniqueness/checksums, compatibility matching, channel percentages, and required provenance before persistence.

Artifacts may carry metadata, but these keys must not collide with the canonical fields `id`, `name`, `version`, `target`, `checksum`, or `created_at`; such collisions now surface as validation errors before persistence.

Compatibility rules are compared against the manifest artifacts, so unknown conditions or allowed targets produce explicit errors explaining that the rule does not map to any deployed target.
