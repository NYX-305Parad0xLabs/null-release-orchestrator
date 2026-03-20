from uuid import uuid4

import pytest

from release_orchestrator.domain.models import (
    ArtifactRecord,
    ArtifactTarget,
    CompatibilityMatrix,
    CompatibilityRule,
    ReleaseExportBundle,
    ReleaseLineage,
    ReleaseManifest,
    ReleaseProvenance,
    ReleaseStatus,
    RolloutChannel,
)
from release_orchestrator.repositories.sqlite_store import SQLiteReleaseRepository
from release_orchestrator.services.compatibility import CompatibilityService
from release_orchestrator.services.lineage import LineageService
from release_orchestrator.services.manifest import ManifestService
from release_orchestrator.services.provenance import ProvenanceService
from release_orchestrator.services.rollout import RolloutService
from release_orchestrator.services.seed import seed_demo
from release_orchestrator.validation.validator import ManifestValidator


# helper factories

def _artifact(target: ArtifactTarget) -> ArtifactRecord:
    return ArtifactRecord(
        id=str(uuid4()),
        name=f"pkg-{target.value}",
        version="0.1",
        target=target,
        checksum="sha256:demo",
    )


def _manifest(release_id: str = "release-1") -> ReleaseManifest:
    return ReleaseManifest(
        id=release_id,
        name="release",
        version="0.1",
        status=ReleaseStatus.draft,
        artifacts=[_artifact(ArtifactTarget.linux)],
        compatibility=CompatibilityMatrix(
            id="compat-1",
            release_id=release_id,
            rules=[CompatibilityRule(condition=ArtifactTarget.linux.value, allowed=[ArtifactTarget.container.value])],
        ),
        channels=[RolloutChannel(id="channel-1", name="alpha", description="alpha", percentage=10.0)],
        changelog=[],
        lineage=ReleaseLineage(release_id=release_id, parent_release_id=None, lineage=[release_id]),
        decision=None,
        provenance=ReleaseProvenance(source_commit="abc", builder="ci", environment="local"),
    )


def _services(repo: SQLiteReleaseRepository):
    validator = ManifestValidator()
    compatibility = CompatibilityService()
    lineage = LineageService(repo)
    provenance = ProvenanceService()
    manifest_service = ManifestService(repo, validator, compatibility, lineage, provenance)
    rollout_service = RolloutService(repo, manifest_service)
    return manifest_service, rollout_service


# tests

def test_manifest_persistence(tmp_path):
    repo = SQLiteReleaseRepository(tmp_path / "release.db")
    manifest_service, _ = _services(repo)
    manifest = _manifest()
    manifest_service.create(manifest)
    persisted = manifest_service.get(manifest.id)
    assert persisted is not None
    assert persisted.status == ReleaseStatus.validated
    assert manifest_service.list()


def test_manifest_validator_rejects_metadata_conflicts():
    manifest = _manifest()
    manifest.artifacts[0].metadata["target"] = "linux"
    result = ManifestValidator().validate(manifest)
    assert not result.success
    assert "metadata conflicts" in "".join(result.errors)


def test_channel_assignment_limits(tmp_path):
    repo = SQLiteReleaseRepository(tmp_path / "release.db")
    manifest_service, rollout_service = _services(repo)
    manifest = _manifest()
    manifest_service.create(manifest)
    with pytest.raises(ValueError):
        rollout_service.assign_channel(
            manifest.id,
            RolloutChannel(id="channel-2", name="beta", description="beta", percentage=95.0),
        )


def test_channel_assignment_rejects_duplicate_ids(tmp_path):
    repo = SQLiteReleaseRepository(tmp_path / "release.db")
    manifest_service, rollout_service = _services(repo)
    manifest = _manifest()
    manifest_service.create(manifest)
    with pytest.raises(ValueError) as excinfo:
        rollout_service.assign_channel(
            manifest.id,
            RolloutChannel(id="channel-1", name="alpha-replay", description="duplicate", percentage=5.0),
        )
    assert "channel id must be unique" in str(excinfo.value)


def test_promote_records_decision(tmp_path):
    repo = SQLiteReleaseRepository(tmp_path / "release.db")
    manifest_service, rollout_service = _services(repo)
    manifest = _manifest()
    manifest_service.create(manifest)
    promoted = rollout_service.promote(manifest.id, reason="testing promotion")
    assert promoted.status == ReleaseStatus.promoted
    assert promoted.decision and promoted.decision.reason == "testing promotion"


def test_promote_revalidates_compatibility(tmp_path):
    repo = SQLiteReleaseRepository(tmp_path / "release.db")
    manifest_service, rollout_service = _services(repo)
    manifest = _manifest()
    manifest_service.create(manifest)
    modified = manifest_service.get(manifest.id)
    assert modified
    modified.compatibility.rules = []
    repo.save_manifest(modified)
    with pytest.raises(ValueError) as excinfo:
        rollout_service.promote(manifest.id)
    assert "compatibility matrix requires" in str(excinfo.value)


def test_manifest_validate_reports_compatibility(tmp_path):
    repo = SQLiteReleaseRepository(tmp_path / "release.db")
    manifest_service, _ = _services(repo)
    manifest = _manifest()
    manifest.compatibility.rules = []
    repo.save_manifest(manifest)
    validation_result = manifest_service.validate(manifest.id)
    assert not validation_result.success
    assert "compatibility matrix requires" in "".join(validation_result.errors)


def test_lineage_service_deduplicates_lineage(tmp_path):
    repo = SQLiteReleaseRepository(tmp_path / "release.db")
    lineage_service = LineageService(repo)
    parent = _manifest("release-parent")
    repo.save_manifest(parent)
    child = _manifest("release-child")
    child.lineage = ReleaseLineage(release_id=child.id, parent_release_id=parent.id, lineage=[parent.id])
    lineage_service.ensure(child)
    assert child.lineage.lineage == [parent.id, child.id]


def test_export_persistence_is_deterministic(tmp_path):
    repo = SQLiteReleaseRepository(tmp_path / "release.db")
    manifest_service, _ = _services(repo)
    manifest = _manifest()
    manifest_service.create(manifest)
    persisted = manifest_service.get(manifest.id)
    assert persisted
    bundle_one = ReleaseExportBundle(release_id=manifest.id, manifest=persisted)
    repo.save_export(bundle_one)
    bundle_two = ReleaseExportBundle(release_id=manifest.id, manifest=persisted)
    repo.save_export(bundle_two)
    exports = repo.list_exports(manifest.id)
    assert len(exports) == 2
    assert exports[0].exported_at >= exports[1].exported_at
    assert exports[0].manifest == exports[1].manifest
    assert exports[0].exported_at.tzinfo is not None


def test_seed_demo_idempotent(tmp_path):
    repo = SQLiteReleaseRepository(tmp_path / "release.db")
    validator = ManifestValidator()
    compatibility = CompatibilityService()
    lineage = LineageService(repo)
    provenance = ProvenanceService()
    manifest_service = ManifestService(repo, validator, compatibility, lineage, provenance)
    seed_demo(manifest_service)
    first = manifest_service.get("release-demo-1")
    assert first is not None
    seed_demo(manifest_service)
    second = manifest_service.get("release-demo-1")
    assert second is not None


def test_manifest_service_blocks_metadata_conflict(tmp_path):
    repo = SQLiteReleaseRepository(tmp_path / 'release.db')
    manifest_service, _ = _services(repo)
    manifest = _manifest()
    manifest.artifacts[0].metadata['name'] = 'collision'
    with pytest.raises(ValueError) as excinfo:
        manifest_service.create(manifest)
    assert 'metadata conflicts' in str(excinfo.value)

def test_provenance_timestamp_injected(tmp_path):
    repo = SQLiteReleaseRepository(tmp_path / 'release.db')
    manifest_service, _ = _services(repo)
    manifest = _manifest()
    manifest.provenance.timestamp = None
    manifest_service.create(manifest)
    stored = manifest_service.get(manifest.id)
    assert stored and stored.provenance and stored.provenance.timestamp

def test_lineage_handles_missing_parent(tmp_path):
    repo = SQLiteReleaseRepository(tmp_path / 'release.db')
    manifest_service, _ = _services(repo)
    manifest = _manifest()
    manifest.lineage = ReleaseLineage(release_id=manifest.id, parent_release_id='missing', lineage=[])
    manifest_service.create(manifest)
    stored = manifest_service.get(manifest.id)
    assert stored and stored.lineage
    assert stored.lineage.lineage == ['missing', manifest.id]

def test_manifest_validation_surface_unknown_allowed(tmp_path):
    repo = SQLiteReleaseRepository(tmp_path / 'release.db')
    manifest_service, _ = _services(repo)
    manifest = _manifest()
    manifest.compatibility.rules = [CompatibilityRule(condition=ArtifactTarget.linux.value, allowed=['ghost-target'])]
    repo.save_manifest(manifest)
    errors = manifest_service.validate(manifest.id).errors
    assert any('not a recognized artifact target' in err for err in errors)