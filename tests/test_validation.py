from uuid import uuid4

from release_orchestrator.domain.models import (
    ArtifactRecord,
    ArtifactTarget,
    CompatibilityMatrix,
    CompatibilityRule,
    ReleaseLineage,
    ReleaseManifest,
    ReleaseProvenance,
    RolloutChannel,
)
from release_orchestrator.repositories.sqlite_store import SQLiteReleaseRepository
from release_orchestrator.services.compatibility import CompatibilityService
from release_orchestrator.services.lineage import LineageService
from release_orchestrator.services.manifest import ManifestService
from release_orchestrator.services.provenance import ProvenanceService
from release_orchestrator.services.rollout import RolloutService
from release_orchestrator.validation.validator import ManifestValidator


def _artifact(target: ArtifactTarget) -> ArtifactRecord:
    return ArtifactRecord(
        id=str(uuid4()),
        name=f"pkg-{target.value}",
        version="0.1",
        target=target,
        checksum="sha256:demo",
    )


def _manifest() -> ReleaseManifest:
    return ReleaseManifest(
        id="release-1",
        name="release",
        version="0.1",
        status="draft",
        artifacts=[_artifact(ArtifactTarget.linux)],
        compatibility=CompatibilityMatrix(
            id="compat-1",
            release_id="release-1",
            rules=[CompatibilityRule(condition=ArtifactTarget.linux.value, allowed=[ArtifactTarget.container.value])],
        ),
        channels=[RolloutChannel(id="channel-1", name="alpha", description="alpha", percentage=10.0)],
        changelog=[],
        lineage=ReleaseLineage(release_id="release-1", parent_release_id=None, lineage=["release-0"]),
        decision=None,
        provenance=ReleaseProvenance(source_commit="abc", builder="ci", environment="local"),
    )


def _manifest_service(repo: SQLiteReleaseRepository):
    validator = ManifestValidator()
    compatibility = CompatibilityService()
    lineage = LineageService(repo)
    provenance = ProvenanceService()
    manifest_service = ManifestService(repo, validator, compatibility, lineage, provenance)
    rollout_service = RolloutService(repo, validator)
    return manifest_service, rollout_service


def test_manifest_validation_success():
    manifest = _manifest()
    result = ManifestValidator().validate(manifest)
    assert result.success


def test_manifest_validation_fails_for_missing_checksum():
    manifest = _manifest()
    manifest.artifacts[0].checksum = ""
    result = ManifestValidator().validate(manifest)
    assert not result.success
    assert "missing a checksum" in "".join(result.errors)


def test_manifest_service_blocks_invalid_compatibility(tmp_path):
    repo = SQLiteReleaseRepository(tmp_path / "release.db")
    manifest_service, _ = _manifest_service(repo)
    manifest = _manifest()
    manifest.compatibility.rules = []
    try:
        manifest_service.create(manifest)
    except ValueError as exc:
        assert "compatibility matrix requires at least one rule" in str(exc)
    else:
        assert False, "expected validation error"


def test_compatibility_service_rejects_unknown_allowed():
    compatibility = CompatibilityMatrix(
        id="compat-1",
        release_id="release-1",
        rules=[CompatibilityRule(condition=ArtifactTarget.linux.value, allowed=["unknown"])],
    )
    manifest = _manifest()
    result = CompatibilityService().validate(compatibility, manifest.artifacts)
    assert not result.success
    assert "not a recognized artifact target" in "".join(result.errors)
