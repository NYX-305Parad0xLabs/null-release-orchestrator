from __future__ import annotations

from release_orchestrator.domain.models import ReleaseDecision, ReleaseManifest, ReleaseStatus, RolloutChannel
from release_orchestrator.repositories.sqlite_store import SQLiteReleaseRepository
from release_orchestrator.services.manifest import ManifestService


class RolloutService:
    def __init__(self, repo: SQLiteReleaseRepository, manifest_service: ManifestService) -> None:
        self._repo = repo
        self._manifest_service = manifest_service

    def assign_channel(self, release_id: str, channel: RolloutChannel) -> RolloutChannel:
        manifest = self._repo.get_manifest(release_id)
        if not manifest:
            raise ValueError("release not found")
        if channel.percentage < 0 or channel.percentage > 100:
            raise ValueError("channel percentage must be between 0 and 100")
        if any(existing.id == channel.id for existing in manifest.channels):
            raise ValueError("channel id must be unique per release")
        total_percentage = sum(existing.percentage for existing in manifest.channels) + channel.percentage
        if total_percentage > 100:
            raise ValueError("total channel percentage cannot exceed 100")
        manifest.channels.append(channel)
        self._repo.save_manifest(manifest)
        return channel

    def promote(self, release_id: str, reason: str = "manual promotion") -> ReleaseManifest:
        manifest = self._repo.get_manifest(release_id)
        if not manifest:
            raise ValueError("release not found")
        validation = self._manifest_service.validate(release_id)
        if not validation.success:
            raise ValueError(f"cannot promote invalid manifest: {validation.errors}")
        manifest.status = ReleaseStatus.promoted
        manifest.decision = ReleaseDecision(release_id=release_id, decision="promoted", reason=reason)
        self._repo.save_manifest(manifest)
        return manifest
