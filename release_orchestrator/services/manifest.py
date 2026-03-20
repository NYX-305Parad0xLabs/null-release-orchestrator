from release_orchestrator.domain.models import ReleaseManifest, ReleaseStatus, ReleaseValidationResult
from release_orchestrator.repositories.sqlite_store import SQLiteReleaseRepository
from release_orchestrator.services.compatibility import CompatibilityService
from release_orchestrator.services.lineage import LineageService
from release_orchestrator.services.provenance import ProvenanceService
from release_orchestrator.validation.validator import ManifestValidator


class ManifestService:
    def __init__(
        self,
        repo: SQLiteReleaseRepository,
        validator: ManifestValidator,
        compatibility_service: CompatibilityService,
        lineage_service: LineageService,
        provenance_service: ProvenanceService,
    ) -> None:
        self._repo = repo
        self._validator = validator
        self._compatibility = compatibility_service
        self._lineage = lineage_service
        self._provenance = provenance_service

    def create(self, manifest: ReleaseManifest) -> ReleaseManifest:
        errors = self._gather_errors(manifest)
        if errors:
            raise ValueError(f"manifest validation failed: {errors}")
        manifest.status = ReleaseStatus.validated
        self._lineage.ensure(manifest)
        self._provenance.ensure(manifest)
        self._repo.save_manifest(manifest)
        return manifest

    def list(self) -> list[ReleaseManifest]:
        return self._repo.list_manifests()

    def get(self, release_id: str) -> ReleaseManifest | None:
        return self._repo.get_manifest(release_id)

    def validate(self, release_id: str) -> ReleaseValidationResult:
        manifest = self.get(release_id)
        if not manifest:
            raise ValueError("release not found")
        errors = self._gather_errors(manifest)
        return ReleaseValidationResult(success=not errors, errors=errors)

    def _gather_errors(self, manifest: ReleaseManifest) -> list[str]:
        validation = self._validator.validate(manifest)
        compatibility = self._compatibility.validate(manifest.compatibility, manifest.artifacts)
        return validation.errors + compatibility.errors
