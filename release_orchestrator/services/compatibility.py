from typing import Iterable

from release_orchestrator.domain.models import (
    ArtifactRecord,
    ArtifactTarget,
    CompatibilityMatrix,
    ReleaseValidationResult,
)


class CompatibilityService:
    def validate(self, matrix: CompatibilityMatrix | None, artifacts: Iterable[ArtifactRecord]) -> ReleaseValidationResult:
        if not matrix:
            return ReleaseValidationResult(success=True)

        artifact_targets = {artifact.target.value for artifact in artifacts}
        target_values = {target.value for target in ArtifactTarget}
        errors: list[str] = []

        if not matrix.rules:
            errors.append("compatibility matrix requires at least one rule")

        seen_conditions: set[str] = set()
        for rule in matrix.rules:
            if not rule.condition:
                errors.append("compatibility rule missing condition")
                continue
            if rule.condition in seen_conditions:
                errors.append(f"duplicate compatibility rule for '{rule.condition}'")
            seen_conditions.add(rule.condition)
            if rule.condition not in artifact_targets:
                errors.append(f"rule condition '{rule.condition}' does not match any artifact target")
            if not rule.allowed:
                errors.append(f"rule '{rule.condition}' must allow at least one target")
            for allowed in rule.allowed:
                if allowed not in target_values:
                    errors.append(f"allowed target '{allowed}' is not a recognized artifact target")
        success = not errors
        return ReleaseValidationResult(success=success, errors=errors)
