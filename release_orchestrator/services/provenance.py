from datetime import datetime, timezone
from release_orchestrator.domain.models import ReleaseManifest


class ProvenanceService:
    def ensure(self, manifest: ReleaseManifest) -> None:
        if not manifest.provenance:
            raise ValueError("provenance metadata is required for every release")
        if not manifest.provenance.timestamp:
            manifest.provenance.timestamp = datetime.now(timezone.utc)
