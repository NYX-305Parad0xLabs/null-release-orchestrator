from release_orchestrator.domain.models import ReleaseLineage, ReleaseManifest
from release_orchestrator.repositories.sqlite_store import SQLiteReleaseRepository


class LineageService:
    def __init__(self, repo: SQLiteReleaseRepository):
        self._repo = repo

    def ensure(self, manifest: ReleaseManifest) -> None:
        if not manifest.lineage:
            manifest.lineage = ReleaseLineage(release_id=manifest.id, parent_release_id=None, lineage=[manifest.id])
            return

        lineage_ids = [manifest.id]
        if manifest.lineage.parent_release_id:
            parent = self._repo.get_manifest(manifest.lineage.parent_release_id)
            if parent and parent.lineage:
                lineage_ids = parent.lineage.lineage + [manifest.id]
            else:
                lineage_ids = [manifest.lineage.parent_release_id, manifest.id]
        elif manifest.id not in manifest.lineage.lineage:
            lineage_ids = manifest.lineage.lineage + [manifest.id]
        manifest.lineage.lineage = list(dict.fromkeys(lineage_ids))
