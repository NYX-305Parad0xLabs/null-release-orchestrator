from release_orchestrator.domain.models import (
    ReleaseManifest,
    ReleaseValidationResult,
)


class ManifestValidator:
    def validate(self, manifest: ReleaseManifest) -> ReleaseValidationResult:
        errors: list[str] = []
        reserved_fields = {"id", "name", "version", "target", "checksum", "created_at"}

        if not manifest.artifacts:
            errors.append("no artifacts declared")

        artifact_ids = {artifact.id for artifact in manifest.artifacts}

        if manifest.compatibility and manifest.compatibility.release_id != manifest.id:
            errors.append("compatibility matrix release_id must match manifest id")
        if len(artifact_ids) != len(manifest.artifacts):
            errors.append("artifact ids must be unique")

        for artifact in manifest.artifacts:
            if not artifact.checksum:
                errors.append(f"artifact '{artifact.id}' is missing a checksum")
            conflicts = reserved_fields & set(artifact.metadata.keys())
            if conflicts:
                errors.append(
                    f"artifact '{artifact.id}' metadata conflicts with reserved fields: {', '.join(sorted(conflicts))}"
                )

        if not manifest.provenance:
            errors.append("provenance metadata is required")

        channel_percentages = [channel.percentage for channel in manifest.channels]
        if any(p < 0 or p > 100 for p in channel_percentages):
            errors.append("channel percentages must be between 0 and 100")
        if sum(channel_percentages) > 100:
            errors.append("total channel percentage cannot exceed 100")

        success = not errors
        return ReleaseValidationResult(success=success, errors=errors)
