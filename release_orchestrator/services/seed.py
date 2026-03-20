from uuid import uuid4

from release_orchestrator.domain.models import (
    ArtifactRecord,
    ArtifactTarget,
    ChangeLogEntry,
    CompatibilityMatrix,
    CompatibilityRule,
    ReleaseDecision,
    ReleaseLineage,
    ReleaseManifest,
    ReleaseProvenance,
    RolloutChannel,
)
from release_orchestrator.services.manifest import ManifestService


def seed_demo(manifest_service: ManifestService) -> None:
    demo_id = "release-demo-1"
    if manifest_service.get(demo_id):
        return
    manifest = ReleaseManifest(
        id=demo_id,
        name="Demo Release",
        version="1.0.0",
        status="draft",
        artifacts=[
            ArtifactRecord(
                id=str(uuid4()),
                name="core-bundle",
                version="1.0.0",
                target=ArtifactTarget.linux,
                checksum="sha256:demo123",
                metadata={"package": "core"},
            ),
            ArtifactRecord(
                id=str(uuid4()),
                name="agent",
                version="1.0.0",
                target=ArtifactTarget.container,
                checksum="sha256:demo456",
                metadata={"package": "agent"},
            ),
        ],
        compatibility=CompatibilityMatrix(
            id="compat-demo",
            release_id=demo_id,
            rules=[CompatibilityRule(condition=ArtifactTarget.linux.value, allowed=[ArtifactTarget.container.value])],
        ),
        channels=[RolloutChannel(id="channel-alpha", name="alpha", description="seed channel", percentage=10.0)],
        changelog=[
            ChangeLogEntry(id=str(uuid4()), release_id=demo_id, summary="initial", details="seed release",),
        ],
        lineage=ReleaseLineage(release_id=demo_id, parent_release_id=None, lineage=[demo_id]),
        decision=ReleaseDecision(release_id=demo_id, decision="created", reason="seed"),
        provenance=ReleaseProvenance(source_commit="demo-commit", builder="local", environment="dev"),
    )
    manifest_service.create(manifest)
